"""4.3 オリジン・Cookie・CORS の試験。標準の unittest だけ。

- Cookie の組み立て（cookie.py）: 属性、__Host-・__Secure- の条件、CR・LF・; の拒否
- CORS のミドルウェア（middleware.cors）: Request を直接渡す（ポートを使わない）
- アプリ（観察用の /lab/…）: Request を直接渡す
- 接続: ソケットペアで Set-Cookie が複数行になること、子プロセスで環境変数からの設定
実行: python3 -I -m unittest discover -s tests -v   （src/Python/wiki-handmade で）
"""

import contextlib
import http.client
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # python -I は cwd を path に入れない

from handmade import app as wiki  # noqa: E402
from handmade import http as hhttp  # noqa: E402
from handmade import server  # noqa: E402
from handmade.cookie import make_cookie, parse_cookie_header  # noqa: E402
from handmade.middleware import cors  # noqa: E402

A, B = "http://127.0.0.1:8005", "http://localhost:8005"


def req(method="GET", target="/", **headers):
    h = [("host", "x")] + [(k.replace("_", "-").lower(), v) for k, v in headers.items()]
    return hhttp.Request(method, target, "HTTP/1.1", h)


class CookieTests(unittest.TestCase):
    def test_attributes(self):
        self.assertEqual(make_cookie("a", "1"), "a=1")
        self.assertEqual(
            make_cookie("sid", "x", max_age=60, path="/app", secure=True, httponly=True, samesite="Lax"),
            "sid=x; Max-Age=60; Path=/app; Secure; HttpOnly; SameSite=Lax",
        )
        self.assertEqual(make_cookie("a", "1", domain="example.com"), "a=1; Domain=example.com")
        self.assertEqual(make_cookie("a", "", max_age=0), "a=; Max-Age=0")  # 消すときの形

    def test_samesite_values(self):
        for v in ("Strict", "Lax"):
            self.assertTrue(make_cookie("a", "1", samesite=v).endswith("SameSite=" + v))
        self.assertTrue(make_cookie("a", "1", samesite="None", secure=True).endswith("Secure; SameSite=None"))
        with self.assertRaises(ValueError):
            make_cookie("a", "1", samesite="None")  # Secure が無い
        with self.assertRaises(ValueError):
            make_cookie("a", "1", samesite="lax")  # 綴りは決まっている

    def test_host_prefix_conditions(self):
        self.assertEqual(make_cookie("__Host-id", "1", secure=True, path="/"), "__Host-id=1; Path=/; Secure")
        bad = [dict(path="/"), dict(secure=True), dict(secure=True, path="/app"),
               dict(secure=True, path="/", domain="example.com")]  # Secure なし・Path なし・Path が / でない・Domain あり
        for kw in bad:
            with self.assertRaises(ValueError, msg=kw):
                make_cookie("__Host-id", "1", **kw)
        with self.assertRaises(ValueError):
            make_cookie("__host-id", "1")  # 接頭辞は大文字小文字を区別しない

    def test_secure_prefix_condition(self):
        make_cookie("__Secure-id", "1", secure=True)
        with self.assertRaises(ValueError):
            make_cookie("__Secure-id", "1")

    def test_header_injection_is_rejected(self):
        for value in ("a\r\nSet-Cookie: x=1", "a\nb", "a\rb", "a;b", "a b", 'a"b', "a,b", "a\x00b"):
            with self.assertRaises(ValueError, msg=value):
                make_cookie("a", value)
        for name in ("a\r\nb", "a b", "a=b", "a;b", ""):
            with self.assertRaises(ValueError, msg=name):
                make_cookie(name, "1")
        for kw in (dict(path="/a\r\nX: y"), dict(path="/a;Secure"), dict(path="a"), dict(domain="a.com\r\nX: y"), dict(domain="a.com; Secure"),
                   dict(max_age="60; Secure"), dict(max_age=True)):
            with self.assertRaises(ValueError, msg=kw):
                make_cookie("a", "1", **kw)

    def test_parse_cookie_header(self):
        self.assertEqual(parse_cookie_header(["a=1; b=2"]), [("a", "1"), ("b", "2")])
        self.assertEqual(parse_cookie_header(["a=1", "a=2"]), [("a", "1"), ("a", "2")])  # 2 行に分かれて届いても、同じ名前は届いた順に残る
        self.assertEqual(parse_cookie_header(["a=b=c; junk; =x"]), [("a", "b=c")])
        self.assertEqual(parse_cookie_header([]), [])


def endpoint(status=200, **headers):
    calls = []

    def f(r):
        calls.append(r)
        return hhttp.Response(status, b"x", {"Content-Type": "text/plain", **headers})

    f.calls = calls
    return f


class CorsTests(unittest.TestCase):
    def run_mw(self, mw, r, ep=None):
        ep = ep or endpoint()
        return mw(r, ep), ep

    def test_default_allows_nothing(self):
        resp, ep = self.run_mw(cors(), req(origin=A))
        self.assertEqual(len(ep.calls), 1)
        self.assertEqual(resp.headers, {"Content-Type": "text/plain"})  # Vary も付かない（設定が空なら何もしない）
        pre, ep = self.run_mw(cors(), req("OPTIONS", origin=A, access_control_request_method="GET"))
        self.assertEqual(len(ep.calls), 1)  # プリフライトとして扱わず、内側（ルータが 405）へ回す

    def test_allowed_origin_is_echoed_with_vary(self):
        mw = cors([A, B])
        for o in (A, B):
            resp, _ = self.run_mw(mw, req(origin=o))
            self.assertEqual(resp.headers["Access-Control-Allow-Origin"], o)
            self.assertEqual(resp.headers["Vary"], "Origin")
            self.assertNotIn("Access-Control-Allow-Credentials", resp.headers)

    def test_disallowed_origin_gets_no_cors_headers_but_is_still_served(self):
        mw = cors([A])
        for o in ("http://127.0.0.1:9999", "http://localhost:8005", "https://127.0.0.1:8005", "null", A + "/", A.upper(), "http://evil.example"):
            resp, ep = self.run_mw(mw, req(origin=o))
            self.assertEqual(len(ep.calls), 1, o)  # 処理はされる。読めるかどうかを決めるのはブラウザ
            self.assertEqual(resp.status, 200)
            self.assertFalse([k for k in resp.headers if k.startswith("Access-Control-")], o)
            self.assertEqual(resp.headers["Vary"], "Origin", o)  # 許さない応答にも付ける（キャッシュが、許した応答を使い回さないように）

    def test_no_origin_header_is_not_a_cors_request(self):
        resp, _ = self.run_mw(cors([A]), req())
        self.assertEqual(resp.headers, {"Content-Type": "text/plain", "Vary": "Origin"})  # CORS のヘッダは無いが、応答は Origin の有無で変わるので Vary は付く
        resp, _ = self.run_mw(cors(["*"]), req())
        self.assertEqual(resp.headers, {"Content-Type": "text/plain"})  # "*" は誰にでも同じ応答なので、Vary も付かない

    def test_vary_is_merged_not_replaced(self):
        resp, _ = self.run_mw(cors([A]), req(origin=A), endpoint(Vary="Accept-Encoding"))
        self.assertEqual(resp.headers["Vary"], "Accept-Encoding, Origin")
        resp, _ = self.run_mw(cors([A]), req(origin=A), endpoint(Vary="origin"))
        self.assertEqual(resp.headers["Vary"], "origin")

    def test_credentials_echo_origin_never_star(self):
        resp, _ = self.run_mw(cors([A], credentials=True), req(origin=A))
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], A)
        self.assertEqual(resp.headers["Access-Control-Allow-Credentials"], "true")
        with self.assertRaises(ValueError):
            cors(["*"], credentials=True)
        with self.assertRaises(ValueError):
            cors([A, "*"], credentials=True)

    def test_wildcard_without_credentials(self):
        resp, _ = self.run_mw(cors(["*"]), req(origin="http://evil.example"))
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], "*")
        self.assertNotIn("Vary", resp.headers)  # 誰にでも同じ応答なので、Origin で変わらない
        self.assertNotIn("Access-Control-Allow-Credentials", resp.headers)

    def test_config_must_be_exact_origins(self):
        for bad in (A + "/", "127.0.0.1:8005", "null", "http://127.0.0.1:8005/path", "ftp://x", "http://*.example.com", ""):
            with self.assertRaises(ValueError, msg=bad):
                cors([bad])

    def pre(self, mw, origin=A, method="POST", headers=None, ep=None):
        h = {"origin": origin, "access_control_request_method": method}
        if headers is not None:
            h["access_control_request_headers"] = headers
        return self.run_mw(mw, req("OPTIONS", "/lab/echo", **h), ep)

    def test_preflight_allowed(self):
        mw = cors([A], methods=("GET", "POST"), headers=("Content-Type", "X-Lab"), max_age=120)
        resp, ep = self.pre(mw, headers="content-type, x-lab")
        self.assertEqual(ep.calls, [])  # 内側を呼ばずに、ここで答える
        self.assertEqual(resp.status, 204)
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], A)
        self.assertEqual(resp.headers["Access-Control-Allow-Methods"], "GET, POST")
        self.assertEqual(resp.headers["Access-Control-Allow-Headers"], "Content-Type, X-Lab")
        self.assertEqual(resp.headers["Access-Control-Max-Age"], "120")
        self.assertEqual(resp.headers["Vary"], "Origin")
        self.assertEqual(resp.body, b"")
        resp, _ = self.pre(mw)  # ヘッダを求めない（Access-Control-Request-Headers なし）
        self.assertEqual(resp.status, 204)

    def test_preflight_with_credentials(self):
        resp, _ = self.pre(cors([A], credentials=True))
        self.assertEqual(resp.headers["Access-Control-Allow-Credentials"], "true")
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], A)

    def test_preflight_denied(self):
        mw = cors([A], methods=("GET", "POST"), headers=("Content-Type",))
        cases = [dict(origin="http://localhost:8005"), dict(method="PUT"), dict(method="post"), dict(headers="x-other"),
                 dict(headers="content-type, x-other")]
        for kw in cases:
            resp, ep = self.pre(mw, **kw)
            self.assertEqual(ep.calls, [], kw)
            self.assertEqual(resp.status, 403, kw)
            self.assertFalse([k for k in resp.headers if k.startswith("Access-Control-")], kw)  # 拒むときは、CORS のヘッダを付けない
            self.assertEqual(resp.headers["Vary"], "Origin")

    def test_options_without_request_method_is_not_a_preflight(self):
        resp, ep = self.run_mw(cors([A]), req("OPTIONS", origin=A))
        self.assertEqual(len(ep.calls), 1)
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], A)  # 普通の OPTIONS 要求として内側へ。応答は単純要求と同じ扱い


class LabTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.mk = lambda **kw: wiki.create_app(str(pathlib.Path(td.name) / "wiki.db"), None, log=lambda line: None, **kw)
        self.app = self.mk()

    def test_contract_responses_have_no_cors_headers_by_default(self):
        resp = self.app(req(origin=A))
        self.assertEqual(resp.status, 200)
        self.assertFalse([k for k in resp.headers if k.startswith("Access-Control-")])
        self.assertNotIn("Vary", {k: v for k, v in resp.headers.items() if "Origin" in v})

    def test_cors_headers_also_on_error_responses(self):
        app = self.mk(cors_origins=[A])
        for target, method, status in (("/api/terms/no-such", "GET", 404), ("/terms", "DELETE", 405)):
            resp = app(req(method, target, origin=A))
            self.assertEqual(resp.status, status)
            self.assertEqual(resp.headers["Access-Control-Allow-Origin"], A)  # 付けないと、ブラウザには 404 でなく CORS の失敗に見える

    def test_preflight_through_the_whole_chain(self):
        app = self.mk(cors_origins=[A])
        resp = app(req("OPTIONS", "/lab/echo", origin=A, access_control_request_method="POST", access_control_request_headers="content-type"))
        self.assertEqual((resp.status, resp.headers["Access-Control-Allow-Origin"]), (204, A))
        resp = app(req("OPTIONS", "/lab/echo", origin=A, access_control_request_method="PUT"))
        self.assertEqual(resp.status, 403)
        resp = app(req("OPTIONS", "/lab/echo", origin=B, access_control_request_method="POST"))
        self.assertEqual(resp.status, 403)
        resp = app(req("OPTIONS", "/lab/echo"))  # 普通の OPTIONS は、ルータの 405
        self.assertEqual(resp.status, 405)

    def test_echo(self):
        app = self.mk(cors_origins=[A], cors_credentials=True)
        body = json.loads(app(req("POST", "/lab/echo", origin=A, cookie="lab=1", x_lab="7", content_type="text/plain")).body)
        self.assertEqual((body["method"], body["origin"], body["cookie"], body["x_lab"]), ("POST", A, "lab=1", "7"))

    def test_cookie_page_without_value_issues_nothing(self):
        resp = self.app(req("GET", "/lab/cookie"))
        self.assertEqual((resp.status, resp.cookies), (200, []))

    def test_cookie_page_issues_with_attributes(self):
        r = self.app(req("GET", "/lab/cookie?value=hello&samesite=Lax&path=/&max_age=60&secure=1&httponly=1"))
        self.assertEqual(r.cookies, ["lab=hello; Max-Age=60; Path=/; Secure; HttpOnly; SameSite=Lax"])
        r = self.app(req("GET", "/lab/cookie?value=hello&prefix=host&secure=1&path=/"))
        self.assertEqual(r.cookies, ["__Host-lab=hello; Path=/; Secure"])
        r = self.app(req("GET", "/lab/cookie?value=hello&prefix=host&path=/lab"))  # 条件を満たさない __Host-: 発行せず、理由を出す
        self.assertEqual(r.cookies, [])
        self.assertIn("lab-error", r.body.decode())
        r = self.app(req("GET", "/lab/cookie?value=hello&max_age="))  # 空欄は「付けない」
        self.assertEqual(r.cookies, ["lab=hello"])

    def test_multiple_set_cookie(self):
        r = self.app(req("GET", "/lab/cookie?value=x&also=1"))
        self.assertEqual(r.cookies, ["lab=x", "lab-also=1; Path=/lab; SameSite=Lax"])
        self.assertNotIn("Set-Cookie", r.headers)  # 辞書には入れない（辞書は 1 つの名前に 1 つの値しか持てない）

    def test_user_input_never_reaches_the_header_raw(self):
        evil = "a\r\nSet-Cookie: pwn=1; Domain=evil.example"
        r = self.app(req("GET", "/lab/cookie?" + "value=" + evil.replace("\r", "%0D").replace("\n", "%0A").replace(" ", "%20")))
        (line,) = r.cookies
        self.assertEqual(line, "lab=a%0D%0ASet-Cookie%3A%20pwn%3D1%3B%20Domain%3Devil.example")
        self.assertFalse("\r" in line or "\n" in line or ";" in line)  # 行を割る CR・LF も、属性を差し込む ; も残らない
        # 最後の砦: 辞書に CR・LF が入った応答は、送り出しが拒む
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        with self.assertRaises(ValueError):
            server.send_response(a, None, hhttp.Response(200, b"", {"X": "a\r\nSet-Cookie: pwn=1"}), True)
        with self.assertRaises(ValueError):
            server.send_response(a, None, self._with_cookie("a\r\nb"), True)
        b.settimeout(0.2)
        with self.assertRaises(TimeoutError):
            b.recv(10)  # 何も書かれていない

    @staticmethod
    def _with_cookie(c):
        r = hhttp.Response(200, b"")
        r.cookies = [c]
        return r

    def test_bad_input_is_422(self):
        for target in ("/lab/cookie?value=x&prefix=nope", "/lab/cookie?value=" + "a" * 101, "/lab/cookie?value=x&max_age=abc", "/lab/cookie?value=x&max_age=-1"):
            self.assertEqual(self.app(req("GET", target)).status, 422, target)

    def test_received_cookies_are_escaped(self):
        r = self.app(req("GET", "/lab/cookie", cookie="a=<script>alert(1)</script>; b=2"))
        text = r.body.decode()
        self.assertNotIn("<script>alert", text)
        self.assertIn("&lt;script&gt;", text)

    def test_page_is_served_and_has_no_inline_user_data(self):
        r = self.app(req("GET", "/lab/page"))
        self.assertEqual(r.status, 200)
        self.assertIn("textContent", r.body.decode())
        self.assertNotIn("innerHTML", r.body.decode())  # 結果は textContent で入れる（応答の値を HTML として解釈しない）


class WireTests(unittest.TestCase):
    def test_two_set_cookie_lines_on_the_wire(self):
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        resp = hhttp.Response(200, b"ok", {"Content-Type": "text/plain"})
        resp.cookies = ["a=1; Path=/", "b=2; Secure; HttpOnly"]
        server.send_response(a, hhttp.Request("GET", "/", "HTTP/1.1", [("host", "x")]), resp, True)
        data = b.recv(4096).decode("latin-1")
        lines = data.split("\r\n")
        self.assertEqual([x for x in lines if x.startswith("Set-Cookie:")], ["Set-Cookie: a=1; Path=/", "Set-Cookie: b=2; Secure; HttpOnly"])


class ProcessTests(unittest.TestCase):
    def start(self, **env):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        e = {k: v for k, v in os.environ.items() if k not in ("HOST", "PORT")}
        e.update({"PORT": "0", "WIKI_DB": str(pathlib.Path(td.name) / "wiki.db"), **env})
        proc = subprocess.Popen([sys.executable, "-m", "handmade"], cwd=ROOT, env=e, stderr=subprocess.PIPE, text=True)

        def stop():
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=5)
            proc.stderr.close()

        self.addCleanup(stop)
        line = proc.stderr.readline()
        self.assertTrue(line.startswith("listening on 127.0.0.1:"), line)
        return http.client.HTTPConnection("127.0.0.1", int(line.strip().rsplit(":", 1)[1]), timeout=5)

    def test_env_configures_cors_and_default_is_closed(self):
        with contextlib.closing(self.start()) as c:
            c.request("GET", "/healthz", headers={"Origin": A})
            r = c.getresponse()
            r.read()
            self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))
        with contextlib.closing(self.start(HANDMADE_CORS_ORIGINS=f"{A}, {B}", HANDMADE_CORS_CREDENTIALS="1")) as c:
            c.request("OPTIONS", "/lab/echo", headers={"Origin": B, "Access-Control-Request-Method": "POST"})
            r = c.getresponse()
            r.read()
            self.assertEqual((r.status, r.getheader("Access-Control-Allow-Origin"), r.getheader("Access-Control-Allow-Credentials")), (204, B, "true"))
            c.request("GET", "/lab/cookie?value=x&also=1")
            r = c.getresponse()
            r.read()
            self.assertEqual(len(r.msg.get_all("Set-Cookie")), 2)


if __name__ == "__main__":
    unittest.main()
