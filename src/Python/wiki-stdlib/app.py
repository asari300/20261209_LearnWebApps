"""用語集 Wiki の基準実装（契約 1.1.1）。Python の標準ライブラリだけ。

wsgiref の上に、WSGI のアプリを 1 つ書いた。読む順番は、上から（設定 → DB → 検証 → リクエストとレスポンス → JSON → HTML → 経路）。
起動: PORT=8000 WIKI_DB=wiki.db WIKI_SEED=seed.json python3 -I app.py
"""

import hmac
import html
import json
import os
import re
import secrets
import sqlite3
import sys
import traceback
from http import HTTPStatus
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import WSGIRequestHandler, make_server

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMEWORK = "python-stdlib"  # /healthz の framework と #fw-name。app.toml の framework と同じ
CONTRACT = "1.1.1"
DB_PATH = os.environ.get("WIKI_DB", "wiki.db")
PAGE_SIZE = 20
MAX_BODY = 1_000_000

CATEGORIES = ("protocol", "rendering", "data-api", "framework", "security", "ui-ux",
              "dev-process", "infrastructure", "hardware", "ai", "semantics")
SLUG_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
STORED = ("broader", "related", "requires", "alternative", "implements")  # 保存する 5 種
SYMMETRIC = ("related", "alternative")
# 応答に出す 8 個の鍵と、画面での見出し
REL_LABELS = {"broader": "上位", "narrower": "下位", "related": "関連", "requires": "前提",
              "required_by": "前提とされる", "alternative": "代替", "implements": "仕様", "implemented_by": "実装"}
# (保存した種類, この語から見た向き) -> 応答の鍵
DERIVED = {("broader", "out"): "broader", ("broader", "in"): "narrower",
           ("related", "out"): "related", ("related", "in"): "related",
           ("requires", "out"): "requires", ("requires", "in"): "required_by",
           ("alternative", "out"): "alternative", ("alternative", "in"): "alternative",
           ("implements", "out"): "implements", ("implements", "in"): "implemented_by"}


def esc(s):
    return html.escape(s, quote=True)  # 画面に出す値はすべてここを通す


# ---------------------------------------------------------------- DB


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # 外部キーは接続ごとの設定
    return conn


def init_db():
    conn = connect()
    with conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'terms'").fetchone():
            with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
                conn.executescript(f.read())
        seed = os.environ.get("WIKI_SEED")
        if seed and not conn.execute("SELECT 1 FROM terms LIMIT 1").fetchone():
            with open(seed, encoding="utf-8") as f:
                data = json.load(f)
            # 全用語を入れてから関係を入れる。検証し直さない（schema.sql の制約が最後の守り）
            for t in data["terms"]:
                conn.execute("INSERT INTO terms VALUES (?, ?, ?, ?, ?, ?)",
                             (t["slug"], t["ja"], t["en"], t["yomi"], t["definition"], t["category"]))
                conn.executemany("INSERT INTO aliases VALUES (?, ?)", [(t["slug"], a) for a in t["aliases"]])
            conn.executemany("INSERT INTO relations VALUES (?, ?, ?)",
                             [(r["from"], r["type"], r["to"]) for r in data["relations"]])
    conn.close()


def like_pattern(q):
    # % と _ と \ を文字として扱う（ESCAPE '\'）。ASCII の大文字小文字は LIKE の既定で区別しない
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def search(conn, q, limit, offset):
    if len(q) > 500:  # definition の上限より長い語は何にも一致しない（長すぎる LIKE は SQLite が 500 にする）
        return [], 0
    where, args = "", []
    if q:
        p = like_pattern(q)
        where = ("WHERE t.slug LIKE ? ESCAPE '\\' OR t.ja LIKE ? ESCAPE '\\' OR t.en LIKE ? ESCAPE '\\'"
                 " OR t.yomi LIKE ? ESCAPE '\\' OR t.definition LIKE ? ESCAPE '\\'"
                 " OR EXISTS (SELECT 1 FROM aliases a WHERE a.slug = t.slug AND a.alias LIKE ? ESCAPE '\\')")
        args = [p] * 6
    total = conn.execute(f"SELECT COUNT(*) FROM terms t {where}", args).fetchone()[0]
    rows = conn.execute(
        f"SELECT t.slug, t.ja, t.en, t.yomi, t.category, t.definition FROM terms t {where}"
        " ORDER BY t.slug LIMIT ? OFFSET ?", args + [limit, offset]).fetchall()
    return [dict(r) for r in rows], total


def get_term(conn, slug):
    row = conn.execute("SELECT * FROM terms WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        return None
    term = dict(row)
    term["aliases"] = [r[0] for r in conn.execute(
        "SELECT alias FROM aliases WHERE slug = ? ORDER BY alias", (slug,))]
    term["relations"] = {k: [] for k in REL_LABELS}
    rows = conn.execute(
        "SELECT r.type, r.source = :s AS is_out, o.slug, o.ja FROM relations r"
        " JOIN terms o ON o.slug = CASE WHEN r.source = :s THEN r.target ELSE r.source END"
        " WHERE r.source = :s OR r.target = :s ORDER BY o.slug", {"s": slug})
    for r in rows:
        term["relations"][DERIVED[(r["type"], "out" if r["is_out"] else "in")]].append(
            {"slug": r["slug"], "ja": r["ja"]})
    return term


def save_term(conn, t, create):
    """t は validate() を通った値。作成か全置換を 1 つのトランザクションで行う。"""
    slug = t["slug"]
    with conn:
        if create:
            conn.execute("INSERT INTO terms VALUES (?, ?, ?, ?, ?, ?)",
                         (slug, t["ja"], t["en"], t["yomi"], t["definition"], t["category"]))
        else:
            conn.execute("UPDATE terms SET ja = ?, en = ?, yomi = ?, definition = ?, category = ? WHERE slug = ?",
                         (t["ja"], t["en"], t["yomi"], t["definition"], t["category"], slug))
            conn.execute("DELETE FROM aliases WHERE slug = ?", (slug,))
            # 向きのある 3 種はこの語から出る行だけ、対称の 2 種はこの語を含む組をすべて入れ替える
            conn.execute("DELETE FROM relations WHERE (source = ? AND type IN ('broader', 'requires', 'implements'))"
                         " OR (type IN ('related', 'alternative') AND (source = ? OR target = ?))", (slug,) * 3)
        conn.executemany("INSERT INTO aliases VALUES (?, ?)", [(slug, a) for a in t["aliases"]])
        for kind in STORED:
            for other in t["relations"][kind]:
                a, b = (min(slug, other), max(slug, other)) if kind in SYMMETRIC else (slug, other)
                conn.execute("INSERT OR IGNORE INTO relations VALUES (?, ?, ?)", (a, kind, b))


# ---------------------------------------------------------------- 検証（JSON と HTML で共通）


def validate(conn, data, slug=None):
    """(整えた値, [(field, code), …]) を返す。slug が None なら作成で、data['slug'] も検べる。"""
    errs = []

    def text(key, maxlen):
        v = data.get(key)
        if v is None:
            errs.append((key, "required"))
        elif not isinstance(v, str):
            errs.append((key, "invalid_type"))
        elif not v.strip():
            errs.append((key, "required"))
        elif len(v) > maxlen:  # len は Unicode のコードポイントの数
            errs.append((key, "too_long"))
        return v

    if slug is None:
        s = data.get("slug")
        if s is None or (isinstance(s, str) and not s.strip()):
            errs.append(("slug", "required"))
        elif not isinstance(s, str):
            errs.append(("slug", "invalid_type"))
        elif len(s) > 64:
            errs.append(("slug", "too_long"))
        elif s == "new" or not SLUG_RE.fullmatch(s):  # new は /terms/new と重なる
            errs.append(("slug", "invalid_format"))
        else:
            slug = s
    t = {"slug": slug, "ja": text("ja", 100), "en": text("en", 100), "yomi": text("yomi", 100),
         "definition": text("definition", 500)}

    c = data.get("category")
    if c is None or (isinstance(c, str) and not c.strip()):
        errs.append(("category", "required"))
    elif not isinstance(c, str):
        errs.append(("category", "invalid_type"))
    elif c not in CATEGORIES:
        errs.append(("category", "invalid_value"))
    t["category"] = c

    a = data.get("aliases")
    if a is None:
        a = []
    if not isinstance(a, list):
        errs.append(("aliases", "invalid_type"))
        a = []
    if len(a) > 10:  # 重複をまとめる前の数
        errs.append(("aliases", "too_many"))
    for i, x in enumerate(a):
        if not isinstance(x, str):
            errs.append((f"aliases[{i}]", "invalid_type"))
        elif not x.strip():
            errs.append((f"aliases[{i}]", "required"))
        elif len(x) > 100:
            errs.append((f"aliases[{i}]", "too_long"))
    t["aliases"] = list(dict.fromkeys(x for x in a if isinstance(x, str)))

    rel = data.get("relations")
    if rel is None:
        rel = {}
    if not isinstance(rel, dict):
        errs.append(("relations", "invalid_type"))
        rel = {}
    t["relations"] = {}
    for kind in STORED:  # narrower などの逆向きの鍵は無視する
        items = rel.get(kind)
        if items is None:
            items = []
        if not isinstance(items, list):
            errs.append((f"relations.{kind}", "invalid_type"))
            items = []
        for i, x in enumerate(items):
            f = f"relations.{kind}[{i}]"
            if not isinstance(x, str):
                errs.append((f, "invalid_type"))
            elif x == slug:
                errs.append((f, "self_reference"))
            elif not conn.execute("SELECT 1 FROM terms WHERE slug = ?", (x,)).fetchone():
                errs.append((f, "unknown_term"))
        t["relations"][kind] = list(dict.fromkeys(x for x in items if isinstance(x, str)))
    return t, errs


def int_arg(req, name, default, low, high, errs):
    """high が None のときは 2**62（SQLite の整数に収まる大きさ）まで。"""
    v = req.arg(name)
    if v is None:
        return default
    if not re.fullmatch(r"[+-]?[0-9]+", v):
        errs.append((name, "invalid_type"))
        return default
    try:
        n = int(v)
    except ValueError:  # 桁が多すぎる
        n = low - 1
    if n < low or n > (2**62 if high is None else high):
        errs.append((name, "out_of_range"))
        return default
    return n


# ---------------------------------------------------------------- リクエストとレスポンス


class TooBig(Exception):
    pass


class BadRequest(Exception):
    pass


class Req:
    def __init__(self, env):
        self.env = env
        self.method = env["REQUEST_METHOD"]
        self.path = env["PATH_INFO"]
        self.query = parse_qs(env.get("QUERY_STRING", ""), keep_blank_values=True)
        self.cookies = SimpleCookie(env.get("HTTP_COOKIE", ""))
        self._conn = None
        self.new_token = None

    @property
    def conn(self):
        if self._conn is None:
            self._conn = connect()
        return self._conn

    def arg(self, name):
        return self.query.get(name, [None])[0]

    def body(self):
        cl = self.env.get("CONTENT_LENGTH") or "0"
        if not re.fullmatch("[0-9]+", cl):  # -1 だと read が EOF まで待つ
            raise BadRequest
        n = int(cl) if len(cl) < 10 else MAX_BODY + 1
        if n > MAX_BODY:
            raise TooBig
        return self.env["wsgi.input"].read(n)

    def form(self):
        q = parse_qs(self.body().decode("utf-8", "replace"), keep_blank_values=True)
        return {k: v[0] for k, v in q.items()}

    # CSRF: Cookie とフォームの隠し入力に同じトークンを入れ、POST で照合する（double submit cookie）。
    # shortcut: 兄弟ドメインから Cookie を差し込まれる攻撃は防げない。ログインを足す L3 で、セッションに結びつけた署名つきのトークンにする。
    @property
    def token(self):
        c = self.cookies.get("csrf")
        if c:
            return c.value
        if self.new_token is None:
            self.new_token = secrets.token_urlsafe(32)
        return self.new_token

    def csrf_ok(self, form):
        c = self.cookies.get("csrf")
        sent = form.get("csrf_token", "")
        return bool(c) and hmac.compare_digest(c.value.encode(), sent.encode())


def json_resp(status, obj=None, headers=(), ctype="application/json"):
    body = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode()
    return status, [("Content-Type", ctype)] + list(headers), body


def problem(status, errors=None):
    p = {"type": "about:blank", "title": HTTPStatus(status).phrase, "status": status}
    if errors:
        p["errors"] = [{"field": f, "code": c} for f, c in errors]
    return json_resp(status, p, ctype="application/problem+json")


def html_resp(req, status, body, title="用語集 Wiki"):
    page = f"""<!doctype html>
<html lang="ja">
<head><meta charset="utf-8"><title>{esc(title)}</title><link rel="stylesheet" href="/assets/wiki.css"></head>
<body>
<header><a href="/">用語集 Wiki</a></header>
<main>
{body}
</main>
<footer>実装: <span id="fw-name">{FRAMEWORK}</span></footer>
</body>
</html>
"""
    headers = [("Content-Type", "text/html; charset=utf-8")]
    if req.new_token:
        headers.append(("Set-Cookie", f"csrf={req.new_token}; Path=/; HttpOnly; SameSite=Lax"))
    return status, headers, page.encode()


def redirect(location):
    return 303, [("Location", location)], b""


def not_found(req):
    if req.path.startswith("/api/"):
        return problem(404)
    return html_resp(req, 404, "<h1>見つかりません</h1><p><a href=\"/terms\">用語の一覧へ</a></p>")


# ---------------------------------------------------------------- JSON の API


def healthz(req):
    return json_resp(200, {"status": "ok", "framework": FRAMEWORK, "contract": CONTRACT})


def api_list(req):
    errs = []
    limit = int_arg(req, "limit", 20, 1, 100, errs)
    offset = int_arg(req, "offset", 0, 0, None, errs)
    if errs:
        return problem(422, errs)
    items, total = search(req.conn, req.arg("q") or "", limit, offset)
    return json_resp(200, {"items": items, "total": total, "limit": limit, "offset": offset})


def api_get(req, slug):
    term = get_term(req.conn, slug)
    return json_resp(200, term) if term else problem(404)


def json_body(req):
    """(オブジェクト, None) か (None, エラーの応答)。415 → 400 の順。"""
    media = req.env.get("CONTENT_TYPE", "").split(";")[0].strip().lower()
    if media != "application/json":
        return None, problem(415)
    try:
        data = json.loads(req.body().decode("utf-8"))
        json.dumps(data, ensure_ascii=False).encode()  # 孤立サロゲートは、ここで UnicodeEncodeError にする
    except (ValueError, RecursionError):  # UnicodeError も JSONDecodeError も ValueError。深い入れ子は RecursionError
        return None, problem(400)
    if not isinstance(data, dict):
        return None, problem(400)
    return data, None


def api_create(req):
    data, err = json_body(req)
    if err:
        return err
    term, errs = validate(req.conn, data)
    if errs:
        return problem(422, errs)
    if req.conn.execute("SELECT 1 FROM terms WHERE slug = ?", (term["slug"],)).fetchone():
        return problem(409, [("slug", "duplicate")])  # ほかの違反が無いときだけ
    save_term(req.conn, term, create=True)
    return json_resp(201, get_term(req.conn, term["slug"]), [("Location", f"/api/terms/{term['slug']}")])


def api_replace(req, slug):
    if get_term(req.conn, slug) is None:
        return problem(404)
    data, err = json_body(req)
    if err:
        return err
    term, errs = validate(req.conn, data, slug=slug)  # 本文の slug は無視する
    if errs:
        return problem(422, errs)
    save_term(req.conn, term, create=False)
    return json_resp(200, get_term(req.conn, slug))


def api_delete(req, slug):
    if get_term(req.conn, slug) is None:
        return problem(404)
    with req.conn:
        req.conn.execute("DELETE FROM terms WHERE slug = ?", (slug,))  # 別名と関係は ON DELETE CASCADE
    return 204, [], b""


# ---------------------------------------------------------------- HTML の画面


def page_link(q, page, rel, label):
    qs = urlencode({"q": q, "page": page} if q else {"page": page})
    return f'<a rel="{rel}" href="{esc("/terms?" + qs)}">{label}</a>'


def search_form(q=""):
    return ('<form id="search" method="get" action="/terms">'
            f'<input type="search" name="q" value="{esc(q)}"><button>検索</button></form>')


def home(req):
    body = ("<h1>用語集 Wiki</h1>" + search_form() +
            '<p><a href="/terms">用語の一覧</a> <a id="new-link" href="/terms/new">用語を作る</a></p>')
    return html_resp(req, 200, body)


def html_list(req):
    errs = []
    page = int_arg(req, "page", 1, 1, 2**58, errs)  # (page - 1) * 20 が 2**63 に収まる上限
    q = req.arg("q") or ""
    if errs:
        return html_resp(req, 422, error_list(errs))
    items, total = search(req.conn, q, PAGE_SIZE, (page - 1) * PAGE_SIZE)
    lis = "".join(f'<li><a href="/terms/{esc(t["slug"])}">{esc(t["ja"])}</a> <small>{esc(t["en"])}</small></li>'
                  for t in items)
    nav = ""
    if page > 1:
        nav += page_link(q, page - 1, "prev", "前へ")
    if page * PAGE_SIZE < total:
        nav += page_link(q, page + 1, "next", "次へ")
    body = (f"<h1>用語の一覧</h1>{search_form(q)}"
            f'<h2>件数</h2><p id="total">{total}</p><ul id="term-list">{lis}</ul><nav>{nav}</nav>'
            '<p><a id="new-link" href="/terms/new">用語を作る</a></p>')
    return html_resp(req, 200, body)


def html_detail(req, slug):
    t = get_term(req.conn, slug)
    if t is None:
        return not_found(req)
    rels = "".join(
        f'<h2>{label}</h2><ul data-rel="{kind}">' +
        "".join(f'<li><a href="/terms/{esc(r["slug"])}">{esc(r["ja"])}</a></li>' for r in t["relations"][kind]) +
        "</ul>" for kind, label in REL_LABELS.items())
    aliases = "".join(f"<li>{esc(a)}</li>" for a in t["aliases"])
    body = (f'<h1 id="term-ja">{esc(t["ja"])}</h1><p id="term-en">{esc(t["en"])}</p>'
            f'<p id="term-yomi">{esc(t["yomi"])}</p><p id="term-category">{esc(t["category"])}</p>'
            f'<p id="term-definition">{esc(t["definition"])}</p>'
            f'<h2>別名</h2><ul id="term-aliases">{aliases}</ul>{rels}'
            f'<p><a id="edit-link" href="/terms/{esc(slug)}/edit">編集</a> <a href="/terms">一覧へ</a></p>'
            f'<form id="delete-form" method="post" action="/terms/{esc(slug)}/delete">'
            f'{csrf_input(req)}<button>削除</button></form>')
    return html_resp(req, 200, body, t["ja"])


def csrf_input(req):
    return f'<input type="hidden" data-csrf name="csrf_token" value="{esc(req.token)}">'


def error_list(errs):
    lis = "".join(f'<li data-field="{esc(f)}" data-code="{esc(c)}">{esc(f)}: {esc(c)}</li>' for f, c in errs)
    return f'<ul id="errors">{lis}</ul>'


def form_page(req, status, v, slug=None, errs=()):
    """v は入力欄に入れる文字列の辞書。slug が None なら作成のフォーム。"""
    def inp(name, label):
        return f'<p><label>{label} <input name="{name}" value="{esc(v.get(name, ""))}"></label></p>'
    opts = "".join(f'<option value="{c}"{" selected" if c == v.get("category") else ""}>{c}</option>'
                   for c in CATEGORIES)
    fields = (f"<p>slug: <code>{esc(slug)}</code></p>" if slug else inp("slug", "slug")) + \
        inp("ja", "日本語名") + inp("en", "英語名") + inp("yomi", "読み") + inp("aliases", "別名（カンマ区切り）") + \
        f'<p><label>定義 <textarea name="definition">{esc(v.get("definition", ""))}</textarea></label></p>' + \
        f'<p><label>分類 <select name="category">{opts}</select></label></p>' + \
        "".join(inp(k, f"{REL_LABELS[k]}（カンマ区切りの slug）") for k in STORED)
    action = f"/terms/{slug}" if slug else "/terms"
    body = (f"<h1>{'用語を編集' if slug else '用語を作る'}</h1>" + (error_list(errs) if errs else "") +
            f'<form id="term-form" method="post" action="{esc(action)}">{csrf_input(req)}{fields}'
            '<button>保存</button></form><p><a href="/terms">一覧へ</a></p>')
    return html_resp(req, status, body)


def html_new(req):
    return form_page(req, 200, {})


def html_edit(req, slug):
    t = get_term(req.conn, slug)
    if t is None:
        return not_found(req)
    v = {k: t[k] for k in ("ja", "en", "yomi", "definition", "category")}
    v["aliases"] = ", ".join(t["aliases"])
    for k in STORED:
        v[k] = ", ".join(r["slug"] for r in t["relations"][k])
    return form_page(req, 200, v, slug)


def csv(s):
    return [x for x in (p.strip(" \t\r\n\f") for p in s.split(",")) if x]


def submit(req, slug=None):
    """作成（slug が None）と更新の共通。CSRF → 404 → 422 の順。"""
    form = req.form()
    if not req.csrf_ok(form):
        return html_resp(req, 403, "<h1>403</h1><p>CSRF のトークンが無い、または違います。</p>")
    if slug is not None and get_term(req.conn, slug) is None:
        return not_found(req)
    data = {k: form[k] for k in ("ja", "en", "yomi", "definition", "category") if k in form}
    if slug is None and "slug" in form:
        data["slug"] = form["slug"]
    data["aliases"] = csv(form.get("aliases", ""))
    data["relations"] = {k: csv(form.get(k, "")) for k in STORED}
    term, errs = validate(req.conn, data, slug=slug)
    if not errs and slug is None and get_term(req.conn, term["slug"]):
        errs = [("slug", "duplicate")]  # HTML は 409 でなく 422 でフォームを出し直す
    if errs:
        return form_page(req, 422, form, slug, errs)
    save_term(req.conn, term, create=slug is None)
    return redirect(f"/terms/{term['slug']}")


def html_create(req):
    return submit(req)


def html_update(req, slug):
    return submit(req, slug)


def html_delete(req, slug):
    if not req.csrf_ok(req.form()):
        return html_resp(req, 403, "<h1>403</h1><p>CSRF のトークンが無い、または違います。</p>")
    if get_term(req.conn, slug) is None:
        return not_found(req)
    with req.conn:
        req.conn.execute("DELETE FROM terms WHERE slug = ?", (slug,))
    return redirect("/terms")


def css(req):
    with open(os.path.join(HERE, "wiki.css"), "rb") as f:
        return 200, [("Content-Type", "text/css; charset=utf-8")], f.read()


# ---------------------------------------------------------------- 経路と起動

S = r"([^/]+)"
ROUTES = [
    ("GET", r"/healthz", healthz),
    ("GET", r"/", home),
    ("GET", r"/assets/wiki\.css", css),
    ("GET", r"/terms", html_list),
    ("POST", r"/terms", html_create),
    ("GET", r"/terms/new", html_new),
    ("GET", rf"/terms/{S}", html_detail),
    ("GET", rf"/terms/{S}/edit", html_edit),
    ("POST", rf"/terms/{S}", html_update),
    ("POST", rf"/terms/{S}/delete", html_delete),
    ("GET", r"/api/terms", api_list),
    ("POST", r"/api/terms", api_create),
    ("GET", rf"/api/terms/{S}", api_get),
    ("PUT", rf"/api/terms/{S}", api_replace),
    ("DELETE", rf"/api/terms/{S}", api_delete),
]


def dispatch(req):
    path_matched = False
    for method, pattern, handler in ROUTES:
        m = re.fullmatch(pattern, req.path)
        if m:
            path_matched = True
            if method == req.method:
                return handler(req, *m.groups())
    if path_matched:
        return problem(405) if req.path.startswith("/api/") else html_resp(req, 405, "<h1>405</h1>")
    return not_found(req)


def app(env, start_response):
    req = Req(env)
    try:
        status, headers, body = dispatch(req)
    except TooBig:
        status, headers, body = problem(413)
    except BadRequest:
        status, headers, body = problem(400)
    except Exception:
        traceback.print_exc()
        status, headers, body = problem(500)
    finally:
        if req._conn:
            req._conn.close()
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [body]


class Handler(WSGIRequestHandler):
    timeout = 10  # 何も送らない接続が、1 本のサーバ全体を止めないように

    def handle(self):
        try:
            super().handle()
        except TimeoutError:  # 時間切れの接続は、黙って閉じる
            pass


if __name__ == "__main__":
    init_db()
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ["PORT"])
    with make_server(host, port, app, handler_class=Handler) as server:
        print(f"listening on http://{host}:{port}", file=sys.stderr, flush=True)
        server.serve_forever()
