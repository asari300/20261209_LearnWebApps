"""handmade/（ミニフレームワーク）の試験。標準の unittest だけ。

- ルータ、ミドルウェアの鎖、Accept の交渉、ETag と 304、gzip、エスケープ、LIKE のエスケープ: Request を直接アプリに渡す（ポートを使わない）
- 接続まわり（Expect、要求数の上限、Content-Length の重複）: ソケットペア
- 起動: python3 -m handmade を子プロセスで動かし、実際に TCP で確かめる（ポートは 0）
実行: python3 -I -m unittest discover -s tests -v   （src/Python/wiki-handmade で）
"""

import contextlib
import gzip
import http.client
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.parse import urlencode

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # python -I は cwd を path に入れない

from handmade import app as wiki  # noqa: E402
from handmade import http as hhttp  # noqa: E402
from handmade import middleware as mw  # noqa: E402
from handmade import server  # noqa: E402
from handmade.router import Router  # noqa: E402

LONG = "あ" * 200  # gzip の下限（256 バイト）を超える定義にする


def term(slug, ja, definition="定義。", aliases=(), en=None):
    return {"slug": slug, "ja": ja, "en": en or slug, "yomi": "よみ", "aliases": list(aliases),
            "definition": definition, "category": "protocol"}


SEED = {
    "version": 1,
    "terms": [
        term("a-http", "HTTP", LONG, ["ええいち"]),
        term("b-pct", "100%の用語", "100% は割合。"),
        term("c-under", "a_b", "アンダー。"),
        term("d-xss", '<script>alert(1)</script>', '<img src=x onerror=alert(1)> & "quote"', ['<b>x</b>']),
        term("e-back", "back\\slash", "バックスラッシュ。"),
    ],
    "relations": [{"from": "d-xss", "type": "broader", "to": "a-http"}],
}


class TempDir(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = pathlib.Path(td.name)
        (self.dir / "seed.json").write_text(json.dumps(SEED), encoding="utf-8")
        self.db = str(self.dir / "wiki.db")
        self.seed = str(self.dir / "seed.json")


class AppTestCase(TempDir):
    def setUp(self):
        super().setUp()
        self.app = wiki.create_app(self.db, self.seed, log=lambda line: None)

    def call(self, target, method="GET", **headers):
        h = [("host", "x")] + [(k.replace("_", "-").lower(), v) for k, v in headers.items()]
        return self.app(hhttp.Request(method, target, "HTTP/1.1", h))

    def text(self, resp):
        return resp.body.decode()


# ---------------------------------------------------------------- ルータ


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.r = Router()
        self.r.get("/terms/new", lambda req: "new")
        self.r.get("/terms/{slug}", lambda req: req.params["slug"])
        self.r.add("POST", "/terms/{slug}", lambda req: "post")
        self.r.get("/a/{x}/b/{y}", lambda req: dict(req.params))

    def call(self, method, path):
        return self.r(hhttp.Request(method, path, "HTTP/1.1", []))

    def test_params(self):
        self.assertEqual(self.call("GET", "/terms/http"), "http")
        self.assertEqual(self.call("GET", "/a/1/b/2"), {"x": "1", "y": "2"})

    def test_first_registered_wins(self):
        self.assertEqual(self.call("GET", "/terms/new"), "new")

    def test_percent_decoding_is_per_segment(self):
        self.assertEqual(self.call("GET", "/terms/%E3%81%82"), "あ")
        self.assertEqual(self.call("GET", "/terms/a%2Fb"), "a/b")  # %2F は区切りにならない

    def test_params_do_not_cross_segments(self):
        for path in ("/terms/", "/terms/a/b", "/a/1/b", "/nothing"):
            with self.subTest(path=path), self.assertRaises(hhttp.HttpError) as cm:
                self.call("GET", path)
            self.assertEqual(cm.exception.status, 404)

    def test_405_has_allow(self):
        with self.assertRaises(hhttp.HttpError) as cm:
            self.call("DELETE", "/terms/x")
        self.assertEqual(cm.exception.status, 405)
        self.assertEqual(cm.exception.headers["Allow"], "GET, HEAD, POST")

    def test_head_uses_get_route(self):
        self.assertEqual(self.call("HEAD", "/terms/x"), "x")

    def test_unknown_method_on_unknown_path_is_404(self):
        with self.assertRaises(hhttp.HttpError) as cm:
            self.call("DELETE", "/nope")
        self.assertEqual(cm.exception.status, 404)


# ---------------------------------------------------------------- ミドルウェアの鎖


class MiddlewareTests(unittest.TestCase):
    def test_order_in_and_out(self):
        log = []

        def named(name):
            def m(req, call_next):
                log.append(f"{name}>")
                resp = call_next(req)
                log.append(f"<{name}")
                return resp
            return m

        endpoint = lambda req: (log.append("endpoint"), hhttp.Response())[1]  # noqa: E731
        mw.chain([named("a"), named("b"), named("c")], endpoint)(None)
        self.assertEqual(log, ["a>", "b>", "c>", "endpoint", "<c", "<b", "<a"])

    def test_short_circuit(self):
        calls = []
        stop = lambda req, nxt: hhttp.Response(403)  # noqa: E731
        handler = mw.chain([stop], lambda req: calls.append(1))
        self.assertEqual(handler(None).status, 403)
        self.assertEqual(calls, [])

    def test_catch_errors(self):
        render = lambda req, status, headers: hhttp.Response(status, b"", headers)  # noqa: E731

        def boom(req):
            raise ValueError("secret detail")

        def nf(req):
            raise hhttp.HttpError(405, "", {"Allow": "GET"})

        req = hhttp.Request("GET", "/", "HTTP/1.1", [])
        self.assertEqual(mw.chain([mw.catch_errors(render)], nf)(req).headers, {"Allow": "GET"})
        stderr, sys.stderr = sys.stderr, open(os.devnull, "w")  # traceback を試験の出力に出さない
        try:
            self.assertEqual(mw.chain([mw.catch_errors(render)], boom)(req).status, 500)
        finally:
            sys.stderr.close()
            sys.stderr = stderr

    def test_access_log_order_decides_whether_500_is_logged(self):
        render = lambda req, status, headers: hhttp.Response(status)  # noqa: E731

        def boom(req):
            raise ValueError

        req = hhttp.Request("GET", "/x", "HTTP/1.1", [])
        stderr, sys.stderr = sys.stderr, open(os.devnull, "w")
        try:
            outer, inner = [], []
            mw.chain([mw.access_log(outer.append), mw.catch_errors(render)], boom)(req)  # 記録が外側
            mw.chain([mw.catch_errors(render), mw.access_log(inner.append)], boom)(req)  # 記録が内側だと、例外が記録を飛ばして抜ける
        finally:
            sys.stderr.close()
            sys.stderr = stderr
        self.assertEqual(len(outer), 1)
        self.assertTrue(outer[0].startswith("GET /x 500 "))
        self.assertEqual(inner, [])


# ---------------------------------------------------------------- Accept の交渉と Accept-Encoding


class NegotiateTests(unittest.TestCase):
    OFFERS = ["text/html", "application/json", "text/plain"]

    def n(self, accept):
        return hhttp.negotiate(accept, self.OFFERS)

    def test_no_header_means_server_first(self):
        self.assertEqual(self.n(None), "text/html")

    def test_wildcards_tie_goes_to_server_order(self):
        self.assertEqual(self.n("*/*"), "text/html")

    def test_exact(self):
        self.assertEqual(self.n("application/json"), "application/json")
        self.assertEqual(self.n("text/plain, application/json"), "application/json")  # q が同じなら、客の書いた順でなく、サーバの並びが先

    def test_q_values(self):
        self.assertEqual(self.n("text/html;q=0.5, application/json"), "application/json")
        self.assertEqual(self.n("application/json;q=0.4, text/plain;q=0.8"), "text/plain")

    def test_specificity_beats_wildcard(self):
        # text/* は 1、ただし text/html は 0（受け付けない）。html は最も細かい範囲の q=0 で外れる
        self.assertEqual(self.n("text/*, text/html;q=0"), "text/plain")

    def test_q_zero_and_nothing_acceptable(self):
        self.assertIsNone(self.n("image/png"))
        self.assertIsNone(self.n("*/*;q=0"))
        self.assertEqual(self.n("*/*;q=0, application/json"), "application/json")

    def test_garbage_q_is_ignored(self):
        self.assertEqual(self.n("application/json;q=abc"), "application/json")

    def test_accept_encoding(self):
        ae = hhttp.accepts_coding
        self.assertTrue(ae("gzip, deflate", "gzip"))
        self.assertTrue(ae("*", "gzip"))
        self.assertFalse(ae("gzip;q=0", "gzip"))
        self.assertFalse(ae("identity", "gzip"))
        self.assertFalse(ae(None, "gzip"))
        self.assertFalse(ae("*;q=0, deflate", "gzip"))


# ---------------------------------------------------------------- 用語集（L0・L1）と、ETag・gzip


class WikiTests(AppTestCase):
    def test_healthz(self):
        r = self.call("/healthz")
        self.assertEqual(json.loads(r.body), {"status": "ok", "framework": "handmade", "contract": "1.1.1"})

    def test_list_and_detail_json(self):
        r = json.loads(self.call("/api/terms").body)
        self.assertEqual([i["slug"] for i in r["items"]], ["a-http", "b-pct", "c-under", "d-xss", "e-back"])
        d = json.loads(self.call("/api/terms/a-http").body)
        self.assertEqual(d["relations"]["narrower"], [{"slug": "d-xss", "ja": SEED["terms"][3]["ja"]}])
        self.assertEqual(self.call("/api/terms/nope").status, 404)
        self.assertEqual(self.call("/api/terms/nope").headers["Content-Type"], "application/problem+json")
        self.assertEqual(self.call("/api/terms?limit=0").status, 422)

    def test_integer_query_arguments(self):
        offset = lambda v: self.call(f"/api/terms?offset={v}")  # noqa: E731
        self.assertEqual(json.loads(offset("0000000000000000000005").body)["offset"], 5)  # 桁が多くても、値が 5 なら 5
        for v, status in (("5", 200), ("%2B5", 200), ("-1", 422), ("x", 422), ("1" * 20, 422), ("9" * 5000, 422), ("-" + "9" * 5000, 422), (str(2**62), 200), (str(2**62 + 1), 422)):
            with self.subTest(offset=v[:30]):
                r = offset(v)
                self.assertEqual(r.status, status)
                if status == 422:  # 型は整数なので、invalid_type ではなく範囲外
                    code = "invalid_type" if v == "x" else "out_of_range"
                    self.assertIn(code, r.body.decode())
        self.assertEqual(self.call("/api/terms?limit=" + "0" * 30 + "7").status, 200)

    def test_no_write_elements_in_l1(self):
        # 書き込みの入口（#new-link・#edit-link・削除フォームと CSRF の隠し入力）は L2 の要素。動かない偽物を出さない
        for path in ("/", "/terms", "/terms/a-http"):
            body = self.call(path).body.decode()
            for word in ("new-link", "edit-link", "delete-form", "data-csrf"):
                self.assertNotIn(word, body, (path, word))

    def test_unknown_page_and_method(self):
        self.assertEqual(self.call("/nope").status, 404)
        r = self.call("/terms", "POST")
        self.assertEqual((r.status, r.headers["Allow"]), (405, "GET, HEAD"))
        self.assertEqual(self.call("/api/terms", "DELETE").headers["Content-Type"], "application/problem+json")

    # ---- LIKE のエスケープ
    def total(self, q):
        return json.loads(self.call("/api/terms?" + hhttp_urlencode(q)).body)["total"]

    def test_like_pattern(self):
        self.assertEqual(wiki.like_pattern("a%b_c\\d"), "%a\\%b\\_c\\\\d%")

    def test_percent_underscore_backslash_are_literals(self):
        self.assertEqual(self.total("%"), 1)  # 100% だけ。ワイルドカードなら 5 語すべてに当たる
        self.assertEqual(self.total("_"), 1)  # a_b だけ
        self.assertEqual(self.total("\\"), 1)  # back\slash だけ
        self.assertEqual(self.total("a_b"), 1)
        self.assertEqual(self.total("h_tp"), 0)  # _ が 1 文字にならない
        self.assertEqual(self.total("H%P"), 0)  # % が任意の文字列にならない
        self.assertEqual(self.total("HTTP"), 1)  # ASCII の大文字小文字は区別しない（slug の a-http に当たる）
        self.assertEqual(self.total(""), 5)

    def test_sql_injection_is_just_a_string(self):
        self.assertEqual(self.total("' OR 1=1 --"), 0)
        self.assertEqual(self.total("x'; DROP TABLE terms; --"), 0)
        self.assertEqual(self.total(""), 5)  # 表は無事

    # ---- HTML のエスケープ
    def test_html_escapes_stored_values(self):
        page = self.text(self.call("/terms/d-xss"))
        self.assertNotIn("<script>", page)
        self.assertNotIn("<img", page)
        self.assertNotIn("<b>x</b>", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt; &amp; &quot;quote&quot;", page)
        self.assertIn('<p id="term-definition">&lt;img', page)  # 前後に空白を足さない

    def test_html_escapes_in_list_and_related_links(self):
        self.assertNotIn("<script>", self.text(self.call("/terms")))
        self.assertNotIn("<script>", self.text(self.call("/terms/a-http")))  # narrower に d-xss の ja が出る

    def test_html_escapes_query_echo(self):
        page = self.text(self.call("/terms?" + hhttp_urlencode('"><script>alert(1)</script>')))
        self.assertNotIn("<script>", page)
        self.assertIn("&quot;&gt;&lt;script&gt;", page)

    def test_pagination_links_keep_q(self):
        many = {**SEED, "terms": [term(f"t-{i:02d}", f"語{i}") for i in range(25)], "relations": []}
        (self.dir / "many.json").write_text(json.dumps(many), encoding="utf-8")
        a = wiki.create_app(str(self.dir / "many.db"), str(self.dir / "many.json"), log=lambda line: None)
        r = a(hhttp.Request("GET", "/terms?q=t-&page=1", "HTTP/1.1", [("host", "x")]))
        self.assertIn('<a rel="next" href="/terms?q=t-&amp;page=2">', self.text(r))
        self.assertNotIn('rel="prev"', self.text(r))
        r = a(hhttp.Request("GET", "/terms?q=t-&page=2", "HTTP/1.1", [("host", "x")]))
        self.assertIn('rel="prev"', self.text(r))
        self.assertNotIn('rel="next"', self.text(r))

    def test_long_q_is_not_a_500(self):
        # 要求行の上限（8192）に近い q まで、LIKE が失敗せず 0 件の 200（実機でも 8166 字は 200、1 字超えは 414）
        for q in ("a" * 600, "a" * 8000, "あ" * 900, "%" * 600):
            with self.subTest(len=len(q)):
                r = self.call("/api/terms?" + hhttp_urlencode(q))
                self.assertEqual(r.status, 200)
                self.assertEqual(json.loads(r.body)["total"], 0)

    # ---- ETag と 304
    def test_etag_is_set_and_stable(self):
        a, b = self.call("/api/terms"), self.call("/api/terms")
        self.assertRegex(a.headers["ETag"], r'^"[0-9a-f]{20}"$')
        self.assertEqual(a.headers["ETag"], b.headers["ETag"])
        self.assertNotEqual(a.headers["ETag"], self.call("/api/terms/b-pct").headers["ETag"])

    def test_if_none_match(self):
        first = self.call("/api/terms/b-pct")
        tag = first.headers["ETag"]
        for value in (tag, f"W/{tag}", f'"zzz", {tag}', "*"):
            with self.subTest(value=value):
                r = self.call("/api/terms/b-pct", if_none_match=value)
                self.assertEqual((r.status, r.body), (304, b""))
                self.assertEqual(r.headers["ETag"], tag)  # 304 も ETag と Cache-Control を繰り返す
                self.assertEqual(r.headers["Cache-Control"], "no-cache")
                self.assertNotIn("Content-Type", r.headers)
        for value in ('"zzz"', tag[:-2] + '0"', ""):
            with self.subTest(value=value):
                self.assertEqual(self.call("/api/terms/b-pct", if_none_match=value).status, 200)

    def test_304_for_head_and_not_for_errors(self):
        tag = self.call("/terms/b-pct").headers["ETag"]
        self.assertEqual(self.call("/terms/b-pct", "HEAD", if_none_match=tag).status, 304)
        r = self.call("/api/terms/nope", if_none_match="*")
        self.assertEqual(r.status, 404)  # 無いものに 304 は返さない
        self.assertNotIn("ETag", r.headers)

    def test_etag_changes_when_content_changes(self):
        tag = self.call("/api/terms/b-pct").headers["ETag"]
        with contextlib.closing(sqlite3.connect(self.db)) as c, c:
            c.execute("UPDATE terms SET definition = '変えた。' WHERE slug = 'b-pct'")
        r = self.call("/api/terms/b-pct", if_none_match=tag)
        self.assertEqual(r.status, 200)
        self.assertNotEqual(r.headers["ETag"], tag)

    # ---- gzip
    def test_gzip_when_asked(self):
        plain = self.call("/api/terms/a-http")
        z = self.call("/api/terms/a-http", accept_encoding="gzip")
        self.assertEqual(z.headers["Content-Encoding"], "gzip")
        self.assertEqual(gzip.decompress(z.body), plain.body)
        self.assertLess(len(z.body), len(plain.body))
        self.assertEqual(z.headers["Vary"], "Accept-Encoding")

    def test_vary_even_when_not_compressed(self):
        for ae in (None, "identity", "gzip;q=0"):
            with self.subTest(ae=ae):
                r = self.call("/api/terms/a-http", **({"accept_encoding": ae} if ae else {}))
                self.assertNotIn("Content-Encoding", r.headers)
                self.assertEqual(r.headers["Vary"], "Accept-Encoding")

    def test_small_and_non_text_bodies_are_not_compressed(self):
        r = self.call("/healthz", accept_encoding="gzip")
        self.assertNotIn("Content-Encoding", r.headers)
        self.assertNotIn("Vary", r.headers)

    def test_gzip_etag_differs_from_identity_and_is_stable(self):
        plain = self.call("/api/terms/a-http").headers["ETag"]
        z1 = self.call("/api/terms/a-http", accept_encoding="gzip")
        z2 = self.call("/api/terms/a-http", accept_encoding="gzip")
        self.assertNotEqual(z1.headers["ETag"], plain)  # 表現が違えば検証子も別（強い検証子）
        self.assertEqual(z1.body, z2.body)  # mtime=0 で、同じ本文は同じバイト列
        self.assertEqual(z1.headers["ETag"], z2.headers["ETag"])
        r = self.call("/api/terms/a-http", accept_encoding="gzip", if_none_match=z1.headers["ETag"])
        self.assertEqual(r.status, 304)
        self.assertEqual(r.headers["Vary"], "Accept-Encoding")
        self.assertNotIn("Content-Encoding", r.headers)
        self.assertEqual(self.call("/api/terms/a-http", if_none_match=z1.headers["ETag"]).status, 200)  # gzip の検証子は、無圧縮の客には効かない

    def test_css_is_cacheable(self):
        r = self.call("/assets/wiki.css")
        self.assertEqual(r.headers["Cache-Control"], "public, max-age=3600")
        self.assertIn(b"--accent", r.body)

    # ---- コンテンツネゴシエーション（/about）
    def test_about_negotiates(self):
        html = self.call("/about")
        self.assertTrue(html.headers["Content-Type"].startswith("text/html"))
        j = self.call("/about", accept="application/json")
        self.assertEqual(json.loads(j.body)["framework"], "handmade")
        t = self.call("/about", accept="text/plain;q=0.9, application/json;q=0.1")
        self.assertTrue(t.headers["Content-Type"].startswith("text/plain"))
        for r in (html, j, t):
            self.assertIn("Accept", r.headers["Vary"])
        self.assertEqual(self.call("/about", accept="*/*").headers["Content-Type"][:9], "text/html")

    def test_about_406(self):
        r = self.call("/about", accept="image/png")
        self.assertEqual(r.status, 406)
        self.assertEqual(r.headers["Vary"], "Accept")

    def test_about_lists_the_chain_in_order(self):
        names = json.loads(self.call("/about", accept="application/json").body)["middleware"]
        self.assertEqual(names, ["access_log", "cors", "catch_errors", "conditional", "gzip_response", "db_session", "router"])


def hhttp_urlencode(q):
    return urlencode({"q": q})


# ---------------------------------------------------------------- 接続まわり（ソケットペア）


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = socket.socketpair()
        self.addCleanup(self.a.close)
        self.addCleanup(self.b.close)

    def test_content_length_duplicates(self):
        def parse(*cls, body=b"abcde"):
            a, b = socket.socketpair()
            self.addCleanup(a.close)
            self.addCleanup(b.close)
            head = "POST / HTTP/1.1\r\nHost: x\r\n" + "".join(f"Content-Length: {c}\r\n" for c in cls) + "\r\n"
            a.sendall(head.encode() + body)
            return hhttp.read_request(hhttp.Reader(b))

        self.assertEqual(parse("5", "5").body, b"abcde")  # 同じ値の重複は 1 つにまとめる
        self.assertEqual(parse("5, 5").body, b"abcde")
        for bad in (("5", "4"), ("5, 4",), ("+5",), ("5, x",)):
            with self.subTest(bad=bad), self.assertRaises(hhttp.HttpError) as cm:
                parse(*bad)
            self.assertEqual(cm.exception.status, 400)

    def test_408_when_the_head_arrived_but_no_body_byte(self):
        old, hhttp.REQUEST_TIMEOUT = hhttp.REQUEST_TIMEOUT, 0.2
        self.addCleanup(setattr, hhttp, "REQUEST_TIMEOUT", old)
        self.a.sendall(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\n\r\n")  # 頭だけ。本文は 1 バイトも来ない（Reader の buf は空になる）
        server.serve(self.b, lambda req: hhttp.Response(200, b"ok"))
        self.a.settimeout(3)
        self.assertTrue(self.a.recv(4096).startswith(b"HTTP/1.1 408 "))

    def test_idle_persistent_connection_is_closed_silently(self):
        old, hhttp.IDLE_TIMEOUT = hhttp.IDLE_TIMEOUT, 0.2
        self.addCleanup(setattr, hhttp, "IDLE_TIMEOUT", old)
        self.a.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")  # 1 つ答えたあと、次の要求が来ない
        server.serve(self.b, lambda req: hhttp.Response(200, b"ok"))
        self.a.settimeout(3)
        out = b""
        while data := self.a.recv(4096):
            out += data
        self.assertEqual(out.count(b"HTTP/1.1 "), 1)  # 408 は付かない
        self.assertNotIn(b" 408 ", out)

    def test_reader_is_not_quadratic_for_tiny_chunks(self):
        n = hhttp.MAX_BODY  # 1 バイトずつの chunked で、上限いっぱいの 1 MiB。bytes を足して切り直す作りだと 24 秒かかり、10 秒の制限（TimeoutError）で落ちる。bytearray なら 3 秒ほど
        raw = b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n" + b"1\r\nx\r\n" * n + b"0\r\n\r\n"
        threading.Thread(target=lambda: (self.a.sendall(raw), self.a.close()), daemon=True).start()
        self.assertEqual(len(hhttp.read_request(hhttp.Reader(self.b)).body), n)

    def test_expect_100_continue_is_answered_before_the_body(self):
        self.a.sendall(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\nExpect: 100-continue\r\n\r\n")
        result = {}
        t = threading.Thread(target=lambda: result.update(req=hhttp.read_request(hhttp.Reader(self.b))))
        t.start()
        self.a.settimeout(3)
        self.assertEqual(self.a.recv(100), b"HTTP/1.1 100 Continue\r\n\r\n")  # 本文を送る前に来る
        self.a.sendall(b"abc")
        t.join(3)
        self.assertEqual(result["req"].body, b"abc")

    def test_unknown_expectation_is_417(self):
        self.a.sendall(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\nExpect: magic\r\n\r\nabc")
        with self.assertRaises(hhttp.HttpError) as cm:
            hhttp.read_request(hhttp.Reader(self.b))
        self.assertEqual(cm.exception.status, 417)

    def test_request_cap_per_connection(self):
        old, server.MAX_REQUESTS_PER_CONNECTION = server.MAX_REQUESTS_PER_CONNECTION, 3
        self.addCleanup(setattr, server, "MAX_REQUESTS_PER_CONNECTION", old)
        one = b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"
        self.a.sendall(one * 5)
        server.serve(self.b, lambda req: hhttp.Response(200, b"ok"))  # 3 つ目の応答で閉じる
        out = b""
        self.a.settimeout(3)
        while data := self.a.recv(4096):
            out += data
        self.assertEqual(out.count(b"HTTP/1.1 200 OK"), 3)
        self.assertEqual(out.count(b"Connection: close"), 1)
        self.assertTrue(out.rstrip().endswith(b"ok"))

    def test_304_and_head_have_no_body(self):
        def one(method, resp):
            a, b = socket.socketpair()
            self.addCleanup(a.close)
            self.addCleanup(b.close)
            server.send_response(b, hhttp.Request(method, "/", "HTTP/1.1", []), resp, keep=True)
            b.close()
            out = b""
            while data := a.recv(4096):
                out += data
            return out

        head = one("HEAD", hhttp.Response(200, b"hello"))
        self.assertIn(b"Content-Length: 5", head)  # GET と同じ長さを言う
        self.assertTrue(head.endswith(b"\r\n\r\n"))
        nm = one("GET", hhttp.Response(304, b"", {"ETag": '"x"'}))
        self.assertNotIn(b"Content-Length", nm)
        self.assertTrue(nm.endswith(b"\r\n\r\n"))


# ---------------------------------------------------------------- 起動（子プロセス、実際の TCP）


class Process:
    def __init__(self, testcase, env_extra=None):
        env = {k: v for k, v in os.environ.items() if k not in ("HOST", "PORT")}
        env.update({"PORT": "0", "WIKI_DB": testcase.db, "WIKI_SEED": testcase.seed, **(env_extra or {})})
        self.proc = subprocess.Popen([sys.executable, "-m", "handmade"], cwd=ROOT, env=env, stderr=subprocess.PIPE, text=True)
        testcase.addCleanup(self.stop)
        line = self.proc.stderr.readline()
        assert line.startswith("listening on "), line
        self.host, port = line.removeprefix("listening on ").strip().rsplit(":", 1)
        self.port = int(port)

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        self.proc.wait(timeout=5)
        self.proc.stderr.close()


class RunTests(TempDir):
    def test_listens_on_loopback_by_default_and_serves(self):
        p = Process(self)
        self.assertEqual(p.host, "127.0.0.1")
        c = http.client.HTTPConnection("127.0.0.1", p.port, timeout=5)
        self.addCleanup(c.close)
        for _ in range(3):  # 1 本の接続で 3 つの要求
            c.request("GET", "/api/terms/a-http", headers={"Accept-Encoding": "gzip"})
            r = c.getresponse()
            body = r.read()
            self.assertEqual((r.status, r.getheader("Content-Encoding")), (200, "gzip"))
            self.assertEqual(json.loads(gzip.decompress(body))["slug"], "a-http")
        tag = r.getheader("ETag")
        c.request("GET", "/api/terms/a-http", headers={"Accept-Encoding": "gzip", "If-None-Match": tag})
        r = c.getresponse()
        self.assertEqual((r.status, r.read(), r.getheader("ETag")), (304, b"", tag))
        c.request("GET", "/api/terms/a-http", headers={"Accept-Encoding": "gzip"})  # 304 のあとも、同じ接続で続けられる
        self.assertEqual(c.getresponse().status, 200)

    def test_chunked_request_to_a_405_route(self):
        p = Process(self)
        with socket.create_connection(("127.0.0.1", p.port), timeout=5) as s:
            s.sendall(b"POST /terms HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n3\r\nabc\r\n0\r\n\r\n")
            out = b""
            while data := s.recv(4096):
                out += data
        self.assertTrue(out.startswith(b"HTTP/1.1 405 Method Not Allowed"))
        self.assertIn(b"Allow: GET, HEAD", out)

    def test_stops_and_releases_the_port(self):
        p = Process(self)
        p.stop()
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", p.port), timeout=1)


if __name__ == "__main__":
    unittest.main()
