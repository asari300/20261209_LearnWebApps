"""用語集 Wiki の L0・L1（契約 1.1.0）を、handmade の部品（ルータ・ミドルウェア・サーバ）の上に書いたもの。

読む順番: 設定 → DB → 応答の作り方 → ハンドラ → 鎖の組み立て（create_app）→ 起動（main）。
起動: PORT=8004 WIKI_DB=wiki.db WIKI_SEED=seed.json python3 -m handmade   （このフォルダで。HOST は省略なら 127.0.0.1）
CORS と Cookie の観察（4.3）: HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005 [HANDMADE_CORS_CREDENTIALS=1] を付ける。観察用の経路は /lab/…（契約に無い）。
契約の URL は HTML（/terms…）と JSON（/api/terms…）をパスで分ける。Accept で出し分ける教材は、契約に無い /about に置いた。
"""

import html
import json
import os
import re
import sqlite3
import sys
from urllib.parse import quote, urlencode

from . import server
from .cookie import make_cookie, parse_cookie_header
from .http import REASONS, HttpError, Response, negotiate
from .middleware import access_log, catch_errors, chain, conditional, cors, gzip_response
from .router import Router

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # app.toml のあるフォルダ。schema.sql と wiki.css がある
FRAMEWORK = "handmade"  # /healthz の framework と #fw-name。app.toml の framework と同じ
CONTRACT = "1.1.0"
PAGE_SIZE = 20

# 応答に出す 8 個の鍵と、画面での見出し
REL_LABELS = {"broader": "上位", "narrower": "下位", "related": "関連", "requires": "前提",
              "required_by": "前提とされる", "alternative": "代替", "implements": "仕様", "implemented_by": "実装"}  # fmt: skip
# (保存した種類, この語から見た向き) -> 応答の鍵。逆向きは保存せず、ここで導く
DERIVED = {("broader", "out"): "broader", ("broader", "in"): "narrower",
           ("related", "out"): "related", ("related", "in"): "related",
           ("requires", "out"): "requires", ("requires", "in"): "required_by",
           ("alternative", "out"): "alternative", ("alternative", "in"): "alternative",
           ("implements", "out"): "implements", ("implements", "in"): "implemented_by"}  # fmt: skip


def esc(s):
    return html.escape(s, quote=True)  # 画面に出す値は、すべてここを通す


# ---------------------------------------------------------------- DB


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # 外部キーは接続ごとの設定
    return conn


def init_db(path, seed=None):
    """無ければスキーマを作り、terms が空で seed があるときだけ初期データを入れる。"""
    conn = connect(path)
    try:
        with conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'terms'").fetchone():
                with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
                    conn.executescript(f.read())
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
    finally:
        conn.close()


def like_pattern(q):
    """部分一致の LIKE パターン。\\ と % と _ を文字として扱う（SQL の側は ESCAPE '\\'）。"""
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def search(conn, q, limit, offset):
    where, args = "", []
    if q:
        cols = " OR ".join(f"t.{c} LIKE ? ESCAPE '\\'" for c in ("slug", "ja", "en", "yomi", "definition"))
        where = f"WHERE {cols} OR EXISTS (SELECT 1 FROM aliases a WHERE a.slug = t.slug AND a.alias LIKE ? ESCAPE '\\')"
        args = [like_pattern(q)] * 6  # 値は必ずプレースホルダで渡す（文字列に埋め込まない）
    total = conn.execute(f"SELECT COUNT(*) FROM terms t {where}", args).fetchone()[0]
    rows = conn.execute(
        f"SELECT t.slug, t.ja, t.en, t.yomi, t.category, t.definition FROM terms t {where}"
        " ORDER BY t.slug LIMIT ? OFFSET ?", [*args, limit, offset]).fetchall()
    return [dict(r) for r in rows], total


def get_term(conn, slug):
    row = conn.execute("SELECT * FROM terms WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        return None
    term = dict(row)
    term["aliases"] = [r[0] for r in conn.execute("SELECT alias FROM aliases WHERE slug = ? ORDER BY alias", (slug,))]
    term["relations"] = {k: [] for k in REL_LABELS}
    rows = conn.execute(
        "SELECT r.type, r.source = :s AS is_out, o.slug, o.ja FROM relations r"
        " JOIN terms o ON o.slug = CASE WHEN r.source = :s THEN r.target ELSE r.source END"
        " WHERE r.source = :s OR r.target = :s ORDER BY o.slug", {"s": slug})
    for r in rows:
        key = DERIVED[(r["type"], "out" if r["is_out"] else "in")]
        term["relations"][key].append({"slug": r["slug"], "ja": r["ja"]})
    return term


# ---------------------------------------------------------------- 応答の作り方


def json_response(status, obj, ctype="application/json", headers=None):
    return Response(status, json.dumps(obj, ensure_ascii=False).encode(),
                    {"Content-Type": ctype, "Cache-Control": "no-cache", **(headers or {})})


def problem(status, errors=None, headers=None):
    """RFC 9457 の problem+json。errors は [(field, code)]。"""
    p = {"type": "about:blank", "title": REASONS[status], "status": status}
    if errors:
        p["errors"] = [{"field": f, "code": c} for f, c in errors]
    return json_response(status, p, "application/problem+json", headers)


def page(status, body, title="用語集 Wiki", headers=None):
    doc = f"""<!doctype html>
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
    return Response(status, doc.encode(), {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-cache", **(headers or {})})


def render_error(req, status, headers):
    """catch_errors に渡す。/api/ は problem+json、それ以外は HTML の画面。"""
    if req.path.startswith("/api/"):
        return problem(status, headers=headers)
    return page(status, f'<h1>{status} {esc(REASONS[status])}</h1><p><a href="/terms">用語の一覧へ</a></p>', headers=headers)


def int_arg(req, name, default, low, high, errs):
    """整数の問い合わせ引数。整数でなければ invalid_type、範囲外なら out_of_range を errs に足し、default を返す。"""
    v = req.arg(name)
    if v is None:
        return default
    if not re.fullmatch(r"[+-]?[0-9]+", v):
        errs.append((name, "invalid_type"))
        return default
    try:
        n = int(v)  # 先頭の 0 は読み捨てる（"0005" は 5）。5000 桁は int() が ValueError にする（桁数の上限 4300）
    except ValueError:
        n = None
    if n is None or abs(n) > 2**62 or n < low or (high is not None and n > high):  # 巨大な数は範囲外（型は整数）
        errs.append((name, "out_of_range"))
        return default
    return n


# ---------------------------------------------------------------- ハンドラ（req.state["conn"] は db_session が入れる）


def healthz(req):
    return json_response(200, {"status": "ok", "framework": FRAMEWORK, "contract": CONTRACT}, headers={"Cache-Control": "no-store"})


def search_form(q=""):
    return ('<form id="search" method="get" action="/terms">'
            f'<input type="search" name="q" value="{esc(q)}"><button>検索</button></form>')


def home(req):
    body = ("<h1>用語集 Wiki</h1>" + search_form() +
            '<p><a href="/terms">用語の一覧</a></p>')
    return page(200, body)


def api_list(req):
    errs = []
    limit = int_arg(req, "limit", 20, 1, 100, errs)
    offset = int_arg(req, "offset", 0, 0, None, errs)
    if errs:
        return problem(422, errs)
    items, total = search(req.state["conn"], req.arg("q") or "", limit, offset)
    return json_response(200, {"items": items, "total": total, "limit": limit, "offset": offset})


def api_get(req):
    term = get_term(req.state["conn"], req.params["slug"])
    if term is None:
        raise HttpError(404)
    return json_response(200, term)


def page_link(q, n, rel, label):
    qs = urlencode({"q": q, "page": n} if q else {"page": n})
    return f'<a rel="{rel}" href="{esc("/terms?" + qs)}">{label}</a>'


def html_list(req):
    errs = []
    n = int_arg(req, "page", 1, 1, None, errs)
    q = req.arg("q") or ""
    if errs:
        return page(422, "<h1>422</h1><p>page は 1 以上の整数です。</p>")
    items, total = search(req.state["conn"], q, PAGE_SIZE, (n - 1) * PAGE_SIZE)
    lis = "".join(f'<li><a href="{esc("/terms/" + quote(t["slug"], safe=""))}">{esc(t["ja"])}</a> <small>{esc(t["en"])}</small></li>'
                  for t in items)
    nav = (page_link(q, n - 1, "prev", "前へ") if n > 1 else "") + (page_link(q, n + 1, "next", "次へ") if n * PAGE_SIZE < total else "")
    body = (f"<h1>用語の一覧</h1>{search_form(q)}"
            f'<h2>件数</h2><p id="total">{total}</p><ul id="term-list">{lis}</ul><nav>{nav}</nav>')
    return page(200, body)


def html_detail(req):
    slug = req.params["slug"]
    t = get_term(req.state["conn"], slug)
    if t is None:
        raise HttpError(404)
    rels = "".join(
        f'<h2>{label}</h2><ul data-rel="{kind}">' +
        "".join(f'<li><a href="{esc("/terms/" + quote(r["slug"], safe=""))}">{esc(r["ja"])}</a></li>' for r in t["relations"][kind]) +
        "</ul>" for kind, label in REL_LABELS.items())
    aliases = "".join(f"<li>{esc(a)}</li>" for a in t["aliases"])
    body = (f'<h1 id="term-ja">{esc(t["ja"])}</h1><p id="term-en">{esc(t["en"])}</p>'
            f'<p id="term-yomi">{esc(t["yomi"])}</p><p id="term-category">{esc(t["category"])}</p>'
            f'<p id="term-definition">{esc(t["definition"])}</p>'
            f'<h2>別名</h2><ul id="term-aliases">{aliases}</ul>{rels}'
            '<p><a href="/terms">一覧へ</a></p>')
    return page(200, body, t["ja"])


def css(req):
    with open(os.path.join(HERE, "wiki.css"), "rb") as f:
        return Response(200, f.read(), {"Content-Type": "text/css; charset=utf-8", "Cache-Control": "public, max-age=3600"})


# ---------------------------------------------------------------- 観察用の経路（契約に無い。4.3）
# /lab/cookie: Cookie の属性を切り替えて発行し、届いた Cookie を見せる。/lab/echo: 別のオリジンから fetch される相手（CORS の対象）。
# /lab/page: 別のポートで起こしたこのサーバから開く、fetch の観察ページ。


def lab_cookie(req):
    errs, issued, note = [], [], ""
    value = req.arg("value")
    if value is not None:
        prefix = {"": "", "host": "__Host-", "secure": "__Secure-"}.get(req.arg("prefix") or "")
        max_age = int_arg(req, "max_age", None, 0, 31536000, errs) if req.arg("max_age") else None  # 空欄は「付けない」
        if prefix is None or len(value) > 100 or errs:
            raise HttpError(422)
        try:
            issued.append(make_cookie(prefix + "lab", quote(value, safe=""),  # 値は利用者の入力。パーセントエンコードしてから入れる（CR・LF・; が残らない）
                                      max_age=max_age, path=req.arg("path") or None, secure=req.arg("secure") == "1",
                                      httponly=req.arg("httponly") == "1", samesite=req.arg("samesite") or None))
        except ValueError as e:
            note = f'<p id="lab-error">発行しなかった: {esc(str(e))}</p>'
        if req.arg("also") == "1":  # 複数の Set-Cookie（1 つの応答に 2 行）
            issued.append(make_cookie("lab-also", "1", path="/lab", samesite="Lax"))
    got = parse_cookie_header(req.all("cookie"))
    rows = "".join(f"<tr><td>{esc(n)}</td><td>{esc(v)}</td></tr>" for n, v in got) or '<tr><td colspan="2">（Cookie は届かなかった）</td></tr>'
    sent = "".join(f"<li><code>{esc(c)}</code></li>" for c in issued) or "<li>（発行していない。value を付けると発行する）</li>"

    def opt(name, values):
        return f'<select name="{name}">' + "".join(f'<option value="{esc(v)}">{esc(v or "（なし）")}</option>' for v in values) + "</select>"

    form = ('<form method="get" action="/lab/cookie">'
            '<label>値 <input name="value" value="hello" maxlength="100"></label> '
            f'<label>接頭辞 {opt("prefix", ["", "host", "secure"])}</label> '
            f'<label>SameSite {opt("samesite", ["", "Strict", "Lax", "None"])}</label> '
            '<label>Path <input name="path" size="8" value="/"></label> '
            '<label>Max-Age <input name="max_age" size="6"></label> '
            '<label><input type="checkbox" name="secure" value="1">Secure</label> '
            '<label><input type="checkbox" name="httponly" value="1">HttpOnly</label> '
            '<label><input type="checkbox" name="also" value="1">もう 1 つ発行</label> '
            '<button>発行</button></form>')
    body = (f"<h1>Cookie の観察</h1>{form}{note}<h2>発行した Set-Cookie</h2><ul id=\"issued\">{sent}</ul>"
            f'<h2>届いた Cookie</h2><table id="received"><tr><th>名前</th><th>値</th></tr>{rows}</table>')
    resp = page(200, body, "Cookie の観察", {"Cache-Control": "no-store"})
    resp.cookies = issued
    return resp


def lab_echo(req):
    """要求が運んできたものを、JSON で返す。資格情報つきで届いたかは cookie で、プリフライトを通ったかは method と x_lab で分かる。"""
    return json_response(200, {"method": req.method, "origin": req.header("origin"), "cookie": req.header("cookie"),
                               "x_lab": req.header("x-lab"), "content_type": req.header("content-type"), "body": req.body.decode("utf-8", "replace")[:200]},
                         headers={"Cache-Control": "no-store"})


LAB_PAGE = """<h1>別のオリジンから fetch する</h1>
<p>このページのオリジン: <code id="me"></code></p>
<p><label>API のオリジン（127.0.0.1 か localhost の http だけ） <input id="api" size="28"></label> <button id="run">実行</button></p>
<table id="out"><thead><tr><th>要求</th><th>結果</th></tr></thead><tbody></tbody></table>
<script>
const q = new URLSearchParams(location.search), api = document.getElementById("api"), tbody = document.querySelector("#out tbody");
api.value = q.get("api") || "http://127.0.0.1:8004";
document.getElementById("me").textContent = location.origin;
const J = {"Content-Type": "application/json"};
const cases = [
  ["1 単純要求: GET", {}],
  ["2 GET + credentials: include", {credentials: "include"}],
  ["3 単純要求: POST text/plain", {method: "POST", headers: {"Content-Type": "text/plain"}, body: "hi"}],
  ["4 プリフライト: POST application/json", {method: "POST", headers: J, body: "{}"}],
  ["5 プリフライト: ヘッダ X-Lab（許可済み）", {headers: {"X-Lab": "1"}}],
  ["6 プリフライト: ヘッダ X-Other（未許可）", {headers: {"X-Other": "1"}}],
  ["7 プリフライト: PUT（未許可のメソッド）", {method: "PUT"}],
  ["8 プリフライト + credentials: include", {credentials: "include", headers: {"X-Lab": "1"}}],
];
function base() {
  try { const u = new URL(api.value); if (u.protocol === "http:" && ["127.0.0.1", "localhost"].includes(u.hostname)) return u.origin; } catch (e) {}
  return null;
}
document.getElementById("run").onclick = async () => {
  tbody.replaceChildren();
  const b = base();
  for (const [label, opts] of cases) {
    const tr = tbody.insertRow(), c1 = tr.insertCell(), c2 = tr.insertCell();
    c1.textContent = label;
    if (!b) { c2.textContent = "API のオリジンが不正（127.0.0.1 か localhost の http だけ）"; continue; }
    try {
      const r = await fetch(b + "/lab/echo", {cache: "no-store", ...opts});
      const j = await r.json();
      c2.textContent = "読めた: " + r.status + " " + JSON.stringify(j);
    } catch (e) { c2.textContent = "失敗: " + e.name + "（理由は Console。JS には CORS の失敗の詳細は渡らない）"; }
  }
};
if (q.get("api")) document.getElementById("run").click();
</script>"""


def lab_page(req):
    return page(200, LAB_PAGE, "fetch の観察", {"Cache-Control": "no-store"})


# ---------------------------------------------------------------- 鎖の組み立て


def db_session(path):
    """要求ごとに SQLite の接続を開いて req.state["conn"] に入れ、応答のあとで閉じる（スレッドごとに別の接続）。"""

    def mw(req, call_next):
        req.state["conn"] = connect(path)
        try:
            return call_next(req)
        finally:
            req.state["conn"].close()

    return mw


ABOUT_TYPES = ["text/html", "application/json", "text/plain"]  # サーバの好みの順（Accept が同点のとき先のもの）


def make_about(router, names):
    """GET /about: 同じ内容を Accept で出し分ける（コンテンツネゴシエーションの教材。契約に無い URL）。"""

    def about(req):
        info = {"framework": FRAMEWORK, "contract": CONTRACT, "middleware": names,
                "routes": [{"method": m, "pattern": p} for m, p, _, _ in router.routes]}
        chosen = negotiate(req.header("accept"), ABOUT_TYPES)
        if chosen is None:  # 出せる型のどれも受け付けない
            # shortcut: 406 の本文に、出せる型の一覧を入れない（RFC 9110 の 15.5.7 は入れることを SHOULD とする）。エラーの画面を共通にしたまま、一覧を渡す道を作るとき直す。
            raise HttpError(406, "not acceptable", {"Vary": "Accept"})
        if chosen == "application/json":
            resp = json_response(200, info)
        elif chosen == "text/plain":
            lines = [f"framework: {FRAMEWORK}", "middleware: " + " -> ".join(names)] + [f"{r['method']} {r['pattern']}" for r in info["routes"]]
            resp = Response(200, ("\n".join(lines) + "\n").encode(), {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-cache"})
        else:
            lis = "".join(f"<li><code>{esc(r['method'])} {esc(r['pattern'])}</code></li>" for r in info["routes"])
            resp = page(200, f"<h1>about</h1><p>middleware: {esc(' -> '.join(names))}</p><ul>{lis}</ul>")
        resp.headers["Vary"] = "Accept"  # 同じ URL でも Accept で本文が変わる。キャッシュに知らせる
        return resp

    return about


def create_app(db_path, seed=None, log=None, cors_origins=(), cors_credentials=False):
    """DB を用意して、ミドルウェアの鎖つきのハンドラ（Request -> Response）を返す。log はアクセスログの書き先（省略は標準エラー出力）。
    cors_origins は CORS で読み取りを許すオリジンの一覧（既定は空 = 何も許さない）。cors_credentials は資格情報つきの要求も許すか。"""
    init_db(db_path, seed)
    router = Router()
    names = ["access_log", "cors", "catch_errors", "conditional", "gzip_response", "db_session", "router"]
    router.get("/healthz", healthz)
    router.get("/", home)
    router.get("/assets/wiki.css", css)
    router.get("/about", make_about(router, names))
    router.get("/terms", html_list)
    router.get("/terms/{slug}", html_detail)
    router.get("/api/terms", api_list)
    router.get("/api/terms/{slug}", api_get)
    router.get("/lab/cookie", lab_cookie)
    router.get("/lab/page", lab_page)
    for method in ("GET", "POST", "PUT", "DELETE"):
        router.add(method, "/lab/echo", lab_echo)
    # 外側から内側へ。access_log は catch_errors の外（500 も記録する）。cors も catch_errors の外（404 や 405 の応答にも CORS のヘッダを付ける。
    # 付けないと、ブラウザは「状態が 404」ではなく「CORS の失敗」としか見えない）。conditional は gzip_response の外（送る形のバイト列で ETag を作る）。
    cors_mw = cors(cors_origins, headers=("Content-Type", "X-Lab"), credentials=cors_credentials)
    return chain([access_log(log) if log else access_log(), cors_mw, catch_errors(render_error), conditional, gzip_response, db_session(db_path)], router)


def main():
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ["PORT"])  # shortcut: HOST で 127.0.0.1 以外も選べるが、学習用なので外へ出さない。
    origins = [o.strip() for o in os.environ.get("HANDMADE_CORS_ORIGINS", "").split(",") if o.strip()]  # 契約の変数ではない。例 http://127.0.0.1:8005
    handler = create_app(os.environ.get("WIKI_DB", "wiki.db"), os.environ.get("WIKI_SEED"), cors_origins=origins,
                         cors_credentials=os.environ.get("HANDMADE_CORS_CREDENTIALS") == "1")
    cert, key = os.environ.get("HANDMADE_TLS_CERT"), os.environ.get("HANDMADE_TLS_KEY")  # 契約の変数ではない。両方あるときだけ TLS
    if bool(cert) != bool(key):
        sys.exit("HANDMADE_TLS_CERT and HANDMADE_TLS_KEY must be set together")
    tls = server.make_tls_context(cert, key, os.environ.get("SSLKEYLOGFILE")) if cert else None
    srv = server.listen(host, port)
    print(f"listening on {host}:{srv.getsockname()[1]}", file=sys.stderr, flush=True)
    if tls:
        print("tls: on (TLS 1.2 or later, ALPN http/1.1)", file=sys.stderr, flush=True)
    server.run(srv, handler, tls)
