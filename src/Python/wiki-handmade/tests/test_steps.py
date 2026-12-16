"""steps/ の試験（標準の unittest だけ。依存を足さない）。

- 解析・chunked: ソケットペアに要求のバイト列を流して、Reader と read_request を直接試す（ポートを使わない）
- サーバ: 各段を子プロセスで起動する。ポートは 0（OS が空きを選ぶ）で、「listening on」の行から読む。終わったら止める
実行: python3 -I -m unittest discover -s tests -v   （src/Python/wiki-handmade で）
"""

import ast
import contextlib
import http.client
import importlib.util
import pathlib
import socket
import subprocess
import sys
import threading
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
STEPS = ROOT / "steps"


def load(filename):
    spec = importlib.util.spec_from_file_location("step_" + filename[:2], STEPS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, str(ROOT))  # python -I は cwd を path に入れない
from handmade import http as HM  # noqa: E402  本物のパーサ。steps/ の写しだけでなく、これにも同じ試験を当てる

STEP3, STEP4 = load("03_parse.py"), load("04_keepalive.py")
PARSERS = (STEP3, STEP4, HM)  # 解析の規則は同じ（HM は Content-Length の重複や Expect などを足したもの）
CHUNKED = (STEP4, HM)  # STEP3 は chunked を読まない


SOCKETS = []  # 試験の間は開けておき、終わったら閉じる


def tearDownModule():
    for s in SOCKETS:
        s.close()


def reader_for(mod, raw, close=True):
    """raw を送り込んだソケットペアの片側につないだ Reader。close=False なら、続きを待つ状態にする。"""
    a, b = socket.socketpair()

    def send():  # ソケットの緩衝は 200 KB ほど。1 MiB の本文は、読む側が動いてからでないと送り切れない
        try:
            a.sendall(raw)
            if close:
                a.close()
        except OSError:  # 読む側が上限で諦めて、試験の終わりに閉じられた
            pass

    threading.Thread(target=send, daemon=True).start()
    SOCKETS.extend([a, b])
    return mod.Reader(b)


@contextlib.contextmanager
def patched_timeout(mod, seconds=0.2):
    old, mod.REQUEST_TIMEOUT = mod.REQUEST_TIMEOUT, seconds
    try:
        yield
    finally:
        mod.REQUEST_TIMEOUT = old


def parse(mod, raw):
    return mod.read_request(reader_for(mod, raw))


def req(start="GET / HTTP/1.1", headers=("Host: x",), body=b""):
    return (start + "\r\n" + "".join(h + "\r\n" for h in headers) + "\r\n").encode() + body


class ParseTests(unittest.TestCase):
    """03・04・handmade/http.py に同じ試験を当てる（04 は 03 を拡張し、handmade は 04 を写して整えたもの。解析の規則は同じ）。"""

    def each(self):
        for mod in PARSERS:
            with self.subTest(step=mod.__name__):
                yield mod

    def assertRejects(self, status, raw, mods=None, message=None):
        for mod in mods or PARSERS:
            with self.subTest(step=mod.__name__):
                with self.assertRaises(mod.HttpError) as cm:
                    parse(mod, raw)
                self.assertEqual(cm.exception.status, status)
                if message:
                    self.assertIn(message, str(cm.exception))  # 別の検査が先に落としても 400 になる形は、理由で見分ける

    def test_normal_get(self):
        for mod in self.each():
            r = parse(mod, req(headers=("Host: x", "Accept:  */*  ", "X-A: 1", "x-a: 2")))
            self.assertEqual((r.method, r.target, r.version), ("GET", "/", "HTTP/1.1"))
            self.assertEqual(r.all("accept"), ["*/*"])  # 前後の空白は落ち、名前は大文字小文字を区別しない
            self.assertEqual(r.all("x-a"), ["1", "2"])
            self.assertEqual(r.body, b"")

    def test_body_by_content_length_and_pipelined_rest(self):
        for mod in self.each():
            raw = req("POST /echo HTTP/1.1", ("Host: x", "Content-Length: 3"), b"abc") + req("GET /b HTTP/1.1")
            rd = reader_for(mod, raw)
            first = mod.read_request(rd)
            self.assertEqual(first.body, b"abc")
            self.assertEqual(mod.read_request(rd).target, "/b")  # 受け取りすぎた分が、次の要求になる

    def test_clean_close_is_none(self):
        for mod in self.each():
            self.assertIsNone(parse(mod, b""))

    def test_cut_off(self):
        self.assertRejects(400, b"GET /ind")
        self.assertRejects(400, b"GET / HTTP/1.1\r\nHost: x\r\n")  # 空行が来ない
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "Content-Length: 10"), b"abc"))  # 本文が足りない

    def test_limits(self):
        self.assertRejects(414, b"GET /" + b"a" * 9000)  # 行末が来ないまま上限を超える
        self.assertRejects(414, b"GET /" + b"a" * 9000 + b" HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertRejects(431, req(headers=("Host: x",) + tuple(f"X-{i}: {'v' * 100}" for i in range(200))))
        self.assertRejects(413, req("POST / HTTP/1.1", ("Host: x", "Content-Length: 1048577")))
        self.assertRejects(413, req("POST / HTTP/1.1", ("Host: x", "Content-Length: " + "9" * 40)))
        self.assertRejects(413, req("POST / HTTP/1.1", ("Host: x", "Content-Length: " + "9" * 5000)))  # int() の桁数の上限（4300）を超える。桁数で先に断らないと ValueError
        for mod in self.each():  # ちょうど上限の本文は通る
            r = parse(mod, req("POST / HTTP/1.1", ("Host: x", f"Content-Length: {1 << 20}"), b"a" * (1 << 20)))
            self.assertEqual(len(r.body), 1 << 20)

    def test_bad_request_line(self):
        for line in ("GET /", "GET  / HTTP/1.1", "GET / HTTP/1.1 x", "G@T / HTTP/1.1", "GET / HTTP/1", "GET / http/1.1",
                     "GET index.html HTTP/1.1", "GET http://x/ HTTP/1.1", "GET * HTTP/1.1", "GET /é HTTP/1.1", "",
                     "GET /a\x01b HTTP/1.1", "GET /a\x7fb HTTP/1.1", "GET /a\tb HTTP/1.1", "GET /a\x00b HTTP/1.1"):  # 対象の中の制御文字  # fmt: skip
            with self.subTest(line=line):
                self.assertRejects(400, req(line))

    def test_bad_lines_and_headers(self):
        self.assertRejects(400, b"GET / HTTP/1.1\nHost: x\n\r\n\r\n")  # CR なしの LF
        self.assertRejects(400, req(headers=("Host: x", "A : b")))  # 名前と ":" の間の空白（RFC 9112 の 5.1）
        self.assertRejects(400, req(headers=("Host: x", "A: b", " folded")))  # obs-fold（5.2）
        self.assertRejects(400, req(headers=("Host: x", "A b: c")))
        self.assertRejects(400, req(headers=("Host: x", "no colon here")))
        self.assertRejects(400, req(headers=()))  # 1.1 で Host が無い
        self.assertRejects(400, req(headers=("Host: x", "Host: y")))  # Host が 2 つ
        self.assertRejects(400, b"GET / HTTP/1.1\r\nHost: x\r\nA: b\x00c\r\n\r\n", message="NUL")
        self.assertRejects(400, b"GET / HTTP/1.1\r\nHost: x\r\nA: b\nB: c\r\n\r\n", message="bare CR or LF")  # 値の途中の LF（行ごとの検査は、これを 1 行と読む）
        self.assertRejects(400, b"GET / HTTP/1.1\r\nHost: x\r\nA: b\rB: c\r\n\r\n", message="bare CR or LF")
        self.assertRejects(400, b"GET / HTTP/1.1\nHost: x\n\r\n\r\n", message="bare CR or LF")
        self.assertRejects(400, req(headers=("Host: x", "A: b", " folded: y")), message="line folding")  # 折り返し。名前の検査でも落ちるので、理由で見る
        self.assertRejects(400, req(headers=("Host: x", "A: b", "\tfolded: y")), message="line folding")
        self.assertRejects(400, req(headers=("Host: x", "Host: x")), message="exactly one Host")
        self.assertRejects(400, req(headers=("A: b",)), message="exactly one Host")

    def test_smuggling_shapes_are_rejected(self):
        # LF の後ろに隠した Transfer-Encoding・Content-Length は、LF を行末と読む相手には本物のヘッダになる
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "A: b\nTransfer-Encoding: chunked")), message="bare CR or LF")
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "A: b\nContent-Length: 5")), message="bare CR or LF")
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "Content-Length: 3", "Transfer-Encoding: chunked")), message="both")
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "Content-Length: 3", "transfer-encoding: gzip")), message="both")  # 併用は、符号化の中身を見る前に断る
        self.assertRejects(400, req("POST / HTTP/1.0", ("Transfer-Encoding: chunked",)), mods=CHUNKED, message="HTTP/1.0")

    def test_leading_blank_line_is_ignored_once_by_handmade_only(self):
        # RFC 9112 の 2.2: 要求行の前の空行は、少なくとも 1 つ無視する（SHOULD）。handmade は 1 つだけ読み捨てる。2 つ以上は、空の要求行で 400
        r = parse(HM, b"\r\n" + req("GET /a HTTP/1.1"))
        self.assertEqual((r.method, r.target), ("GET", "/a"))
        rd = reader_for(HM, b"\r\n" + req("POST /a HTTP/1.1", ("Host: x", "Content-Length: 1"), b"z") + b"\r\n" + req("GET /b HTTP/1.1"))
        self.assertEqual(HM.read_request(rd).body, b"z")  # 持続接続の 2 つ目の要求の前の空行も
        self.assertEqual(HM.read_request(rd).target, "/b")
        self.assertRejects(400, b"\r\n\r\n" + req(), mods=(HM,))
        self.assertRejects(400, b"\r\n", mods=(HM,))  # 空行だけで閉じられた
        self.assertRejects(400, req(""), mods=(STEP3, STEP4))  # 段の簡略版は読み捨てない（学習用の限界。4.1 の本文）

    def test_http_versions(self):
        self.assertRejects(505, req("PRI * HTTP/2.0", ()) + b"SM\r\n\r\n")  # HTTP/2 の前置き
        self.assertRejects(505, req("GET / HTTP/1.2"))
        for mod in self.each():
            self.assertEqual(parse(mod, req("GET / HTTP/1.0", ())).version, "HTTP/1.0")  # 1.0 は Host が無くてよい

    def test_content_length_values(self):
        for bad in ("+5", "-1", "0x5", "5 5", "abc", "", "1.0"):
            with self.subTest(value=bad):
                self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", f"Content-Length: {bad}")))
        self.assertRejects(400, req("POST / HTTP/1.1", ("Host: x", "Content-Length: 3", "Content-Length: 4"), b"abcd"))

    def test_content_length_with_transfer_encoding_is_rejected(self):
        # 要求の密輸の入口。RFC 9112 の 6.1 が拒んでよいとする形を、拒む
        raw = req("POST / HTTP/1.1", ("Host: x", "Content-Length: 3", "Transfer-Encoding: chunked"), b"0\r\n\r\n")
        self.assertRejects(400, raw)

    def test_timeout_mid_request(self):
        for mod in self.each():
            with patched_timeout(mod):
                rd = reader_for(mod, b"GET / HT", close=False)  # 03 は Reader を作った時点から、04 は要求を読み始めた時点から測る
                start = time.monotonic()
                with self.assertRaises(TimeoutError):
                    mod.read_request(rd)
                self.assertLess(time.monotonic() - start, 3)

    def test_step3_rejects_transfer_encoding(self):
        self.assertRejects(501, req("POST / HTTP/1.1", ("Host: x", "Transfer-Encoding: chunked"), b"0\r\n\r\n"), (STEP3,))


class ChunkedTests(unittest.TestCase):
    def decode(self, raw, mod=STEP4):
        return mod.read_chunked(reader_for(mod, raw))

    def test_encode_known_vector(self):
        self.assertEqual(STEP4.encode_chunked([b"Wiki", b"pedia"]), b"4\r\nWiki\r\n5\r\npedia\r\n0\r\n\r\n")
        self.assertEqual(STEP4.encode_chunked([b"", b"a" * 16, b""]), b"10\r\n" + b"a" * 16 + b"\r\n0\r\n\r\n")
        self.assertEqual(STEP4.encode_chunked([]), b"0\r\n\r\n")

    def test_roundtrip(self):
        pieces = [b"a", b"hello\r\nworld", bytes(range(256)) * 3]
        for mod in CHUNKED:
            self.assertEqual(self.decode(STEP4.encode_chunked(pieces), mod), b"".join(pieces))

    def test_decode_extension_uppercase_hex_and_trailer(self):
        raw = b"A;name=v\r\n0123456789\r\n0\r\nX-Trailer: 1\r\n\r\n"
        for mod in CHUNKED:
            self.assertEqual(self.decode(raw, mod), b"0123456789")
            self.assertIsInstance(self.decode(raw, mod), bytes)

    def test_decode_errors(self):
        for raw in (b"+5\r\nhello\r\n0\r\n\r\n", b"0x5\r\nhello\r\n0\r\n\r\n", b"zz\r\n", b"\r\n", b"5_0\r\n",  # 16 進でない
                    b"5\r\nhelloXX0\r\n\r\n",  # データのあとが CRLF でない
                    b"5\r\nhel",  # 途中で切れた
                    b"5\r\nhello\r\n0\r\n"):  # 最後の空行が来ないまま切れた  # fmt: skip
            for mod in CHUNKED:
                with self.subTest(raw=raw, mod=mod.__name__):
                    with self.assertRaises(mod.HttpError) as cm:
                        self.decode(raw, mod)
                    self.assertEqual(cm.exception.status, 400)
        for mod in CHUNKED:
            with self.subTest(mod=mod.__name__):
                with self.assertRaises(mod.HttpError) as cm:
                    self.decode(b"fffffff\r\n", mod)  # 1 つのチャンクが上限を超える
                self.assertEqual(cm.exception.status, 413)
                big = b"90000\r\n" + b"a" * 0x90000 + b"\r\n"  # 1 つ目は上限の内（576 KiB）。合計で超える
                with self.assertRaises(mod.HttpError) as cm:
                    self.decode(big + big + b"0\r\n\r\n", mod)
                self.assertEqual(cm.exception.status, 413)
                self.assertEqual(len(self.decode(big + b"0\r\n\r\n", mod)), 0x90000)
                with self.assertRaises(mod.HttpError) as cm:
                    self.decode(b"100000000\r\n", mod)  # 16 進の 9 桁。桁数の上限（8）で、中身を見る前に 400
                self.assertEqual(cm.exception.status, 400)

    def test_request_with_chunked_body(self):
        raw = req("POST /echo HTTP/1.1", ("Host: x", "Transfer-Encoding: Chunked"), b"2\r\nab\r\n3\r\ncde\r\n0\r\n\r\n")
        for mod in CHUNKED:
            self.assertEqual(parse(mod, raw).body, b"abcde")

    def test_unsupported_codings(self):
        for mod in CHUNKED:
            for te in ("gzip", "gzip, chunked", "identity", "chunked, chunked"):
                with self.subTest(te=te, mod=mod.__name__):
                    with self.assertRaises(mod.HttpError) as cm:
                        parse(mod, req("POST / HTTP/1.1", ("Host: x", f"Transfer-Encoding: {te}"), b"0\r\n\r\n"))
                    self.assertEqual(cm.exception.status, 501)


class TimeoutResponseTests(unittest.TestCase):
    def test_408_for_half_sent_request(self):
        for mod in (STEP3, STEP4):
            for sent in (b"GET / HT", b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\n\r\n"):  # 途中で止まる。頭だけで本文が 0 バイトのものも
                with self.subTest(step=mod.__name__, sent=sent):
                    a, b = socket.socketpair()
                    SOCKETS.append(a)
                    a.sendall(sent)
                    a.settimeout(3)  # 408 が来ないときは、待ち続けずに落とす
                    SOCKETS.append(b)
                    with patched_timeout(mod):
                        mod.serve(b)  # 0.2 秒後に 408 を書いて閉じる
                    self.assertTrue(a.recv(4096).startswith(b"HTTP/1.1 408 "))


class ServerProcess:
    """steps/ の 1 ファイルを子プロセスで起動する。ポートは 0（OS が選ぶ）。"""

    def __init__(self, testcase, filename):
        self.proc = subprocess.Popen(
            [sys.executable, "-I", str(STEPS / filename), "0"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
        )
        testcase.addCleanup(self.stop)
        line = self.proc.stdout.readline()
        assert line.startswith("listening on 127.0.0.1:"), line
        self.port = int(line.rsplit(":", 1)[1])

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()

    def connect(self):
        s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        return s


def recv_all(sock):
    """相手が閉じるまで読む。"""
    out = b""
    while data := sock.recv(4096):
        out += data
    return out


class ServerTests(unittest.TestCase):
    def test_01_echo(self):
        with ServerProcess(self, "01_echo.py").connect() as s:
            s.sendall(b"hello\n")
            self.assertEqual(s.recv(100), b"hello\n")
            s.sendall(b"again\n")
            self.assertEqual(s.recv(100), b"again\n")

    def test_02_fixed_response(self):
        srv = ServerProcess(self, "02_fixed_response.py")
        for path in ("/", "/anything?x=1"):  # 何を聞いても同じ
            with srv.connect() as s:
                s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
                out = recv_all(s)  # Connection: close なので、相手が閉じる
            self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"))
            self.assertTrue(out.endswith(b"\r\n\r\nhello from step 02\n"))
            self.assertIn(b"Content-Length: 19\r\n", out)

    def test_03_routes_and_errors(self):
        srv = ServerProcess(self, "03_parse.py")
        c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
        c.request("GET", "/info?a=1")
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        self.assertIn(b"target=/info?a=1", r.read())
        self.assertEqual(r.getheader("Connection"), "close")  # 段 3 は 1 要求ごとに閉じる
        c.request("POST", "/echo", body=b"abc")
        r = c.getresponse()
        self.assertEqual((r.status, r.read()), (200, b"abc"))
        for method, path, status in (("GET", "/nope", 404), ("DELETE", "/", 405), ("GET", "/echo", 405)):
            c.request(method, path)
            r = c.getresponse()
            self.assertEqual(r.status, status, (method, path))
            r.read()
        c.request("HEAD", "/")
        r = c.getresponse()
        self.assertEqual((r.status, r.getheader("Content-Length"), r.read()), (200, "19", b""))
        c.close()
        with srv.connect() as s:  # 不正な要求: 400 を返して閉じる
            s.sendall(b"GET / HTTP/1.1\r\nHost : x\r\n\r\n")
            out = recv_all(s)
        self.assertTrue(out.startswith(b"HTTP/1.1 400 "))

    def test_04_two_requests_on_one_connection(self):
        srv = ServerProcess(self, "04_keepalive.py")
        c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
        c.request("GET", "/")
        r1 = c.getresponse()
        self.assertEqual((r1.status, r1.read()), (200, b"hello from step 04\n"))
        self.assertIsNone(r1.getheader("Connection"))
        sock = c.sock
        self.assertIsNotNone(sock)  # 応答のあとも、接続が開いている
        c.request("GET", "/info")
        r2 = c.getresponse()
        self.assertEqual(r2.status, 200)
        self.assertIn(b"target=/info", r2.read())
        self.assertIs(c.sock, sock)  # 2 つ目も同じソケットで返った
        c.close()

    def test_04_pipelined_requests_in_one_send(self):
        srv = ServerProcess(self, "04_keepalive.py")
        with srv.connect() as s:
            s.sendall(req("GET /a HTTP/1.1") + req("GET / HTTP/1.1", ("Host: x", "Connection: close")))
            out = recv_all(s)  # 2 つ目が close を求めているので、答えたあと閉じる
        self.assertEqual(out.count(b"HTTP/1.1 "), 2)
        self.assertLess(out.index(b"HTTP/1.1 404 "), out.index(b"HTTP/1.1 200 "))  # 送った順に答える

    def test_04_chunked_response(self):
        srv = ServerProcess(self, "04_keepalive.py")
        c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
        c.request("GET", "/chunked")
        r = c.getresponse()
        self.assertEqual(r.getheader("Transfer-Encoding"), "chunked")
        self.assertIsNone(r.getheader("Content-Length"))
        self.assertEqual(r.read(), b"piece 1\npiece 2\npiece 3\n")
        c.request("GET", "/")  # chunked の終端を正しく書いていれば、同じ接続で次が読める
        self.assertEqual(c.getresponse().status, 200)
        c.close()

    def test_04_chunked_request(self):
        srv = ServerProcess(self, "04_keepalive.py")
        c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
        c.request("POST", "/echo", body=iter([b"ab", b"cde"]), headers={"Transfer-Encoding": "chunked"}, encode_chunked=True)
        r = c.getresponse()
        self.assertEqual((r.status, r.read()), (200, b"abcde"))
        c.close()

    def test_04_http10_closes_and_gets_no_chunked(self):
        srv = ServerProcess(self, "04_keepalive.py")
        with srv.connect() as s:
            s.sendall(b"GET /chunked HTTP/1.0\r\n\r\n")
            out = recv_all(s)
        self.assertIn(b"Content-Length: 24\r\n", out)
        self.assertNotIn(b"Transfer-Encoding", out)

    def test_04_smuggling_shape_gets_400_and_close(self):
        srv = ServerProcess(self, "04_keepalive.py")
        with srv.connect() as s:
            s.sendall(
                b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n"
                b"0\r\n\r\nGET /smuggled HTTP/1.1\r\nHost: x\r\n\r\n"
            )
            out = recv_all(s)  # 閉じられる。2 つ目の要求は処理されない
        self.assertTrue(out.startswith(b"HTTP/1.1 400 "))
        self.assertEqual(out.count(b"HTTP/1.1 "), 1)

    def test_server_stops_and_releases_the_port(self):
        srv = ServerProcess(self, "04_keepalive.py")
        srv.stop()
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", srv.port), timeout=1)


class StdlibOnlyTests(unittest.TestCase):
    def test_only_standard_library(self):
        """steps/・handmade/・lab/・tests/ が import するのは標準ライブラリだけ（プランの 11 の確認と同じ。パッケージ内の相対 import は数えない）。"""
        for path in [*STEPS.glob("*.py"), *(ROOT / "handmade").glob("*.py"), *(ROOT / "lab").glob("*.py"), *(ROOT / "tests").glob("*.py")]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names.add((node.module or "").split(".")[0])
            own = {"handmade", "lab"} if path.parent.name == "tests" else set()  # 試験は、試す相手の handmade と lab を import する
            self.assertFalse(names - set(sys.stdlib_module_names) - {""} - own, path.name)


if __name__ == "__main__":
    unittest.main()
