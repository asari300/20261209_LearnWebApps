"""基準実装 app.py の、契約テスト（Hurl）が当てない入力の試験。標準ライブラリだけ。

実行: cd src/Python/wiki-stdlib && python3 -I -m unittest discover -s tests
"""

import io
import json
import os
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from wsgiref.simple_server import make_server
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402


def call(method, path, body=b"", ctype="application/json", length=None):
    env = {"REQUEST_METHOD": method, "PATH_INFO": path.split("?")[0], "QUERY_STRING": path.partition("?")[2],
           "CONTENT_TYPE": ctype, "wsgi.input": io.BytesIO(body)}
    setup_testing_defaults(env)
    env["CONTENT_LENGTH"] = str(len(body)) if length is None else length
    out = {}
    chunks = app.app(env, lambda status, headers: out.update(status=int(status.split()[0])))
    return out["status"], b"".join(chunks)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        app.DB_PATH = os.path.join(self.tmp.name, "wiki.db")
        app.init_db()
        # 行が無いと SQLite は LIKE を評価せず、長すぎるパターンのエラーも出ない
        t = {"slug": "x-a", "ja": "あ", "en": "a", "yomi": "あ", "definition": "d", "category": "hardware"}
        self.assertEqual(call("POST", "/api/terms", json.dumps(t).encode())[0], 201)


class Inputs(Base):
    def test_content_length_not_digits_is_400(self):
        for cl in ("-1", "abc", "1e3", "+5", "１２"):
            self.assertEqual(call("POST", "/api/terms", b"{}", length=cl)[0], 400, cl)

    def test_content_length_huge_is_413(self):
        self.assertEqual(call("POST", "/api/terms", b"{}", length="9" * 5000)[0], 413)

    def test_huge_numbers_are_422(self):
        for q in ("offset=99999999999999999999", "offset=" + "9" * 5000, "limit=99999999999999999999"):
            status, body = call("GET", "/api/terms?" + q)
            self.assertEqual(status, 422, q)
            self.assertIn("out_of_range", body.decode())
        for q in ("page=99999999999999999999", f"page={2**62}", f"page={2**58 + 1}"):
            self.assertEqual(call("GET", "/terms?" + q)[0], 422, q)
        self.assertEqual(call("GET", f"/api/terms?offset={2**62}")[0], 200)  # 上限ちょうどは通り、空の一覧
        self.assertEqual(call("GET", f"/terms?page={2**58}")[0], 200)

    def test_bad_json_is_400(self):
        for body in (b"[" * 500_000, b'{"ja": "\\ud800"}', b'{"\\udfff": 1}', b"\xff", b"[]"):
            self.assertEqual(call("POST", "/api/terms", body)[0], 400, body[:20])

    def test_long_query_matches_nothing(self):
        for n, total in ((500, 0), (501, 0), (60_000, 0)):
            status, body = call("GET", "/api/terms?q=" + "a" * n)
            self.assertEqual((status, json.loads(body)["total"]), (200, total), n)
        self.assertEqual(call("GET", "/terms?q=" + "a" * 60_000)[0], 200)


class Server(Base):
    def test_silent_connection_does_not_block_the_server(self):
        app.Handler.timeout = 1  # 本番は 10 秒。試験は待たない
        self.addCleanup(setattr, app.Handler, "timeout", 10)
        self.assertEqual(app.Handler.__mro__[1].__name__, "WSGIRequestHandler")
        server = make_server("127.0.0.1", 0, app.app, handler_class=app.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        port = server.server_address[1]
        with socket.create_connection(("127.0.0.1", port)):  # 何も送らない
            start = time.monotonic()
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=8) as r:
                self.assertEqual(r.status, 200)
            self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(app.Handler.timeout, 1)


if __name__ == "__main__":
    unittest.main()
