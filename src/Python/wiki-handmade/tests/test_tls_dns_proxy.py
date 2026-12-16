"""4.4 TLS・DNS・プロキシの試験。標準の unittest だけ。外へは出ない（127.0.0.1 だけ。DNS は固定のバイト列と、127.0.0.1 の UDP の応答役）。

- lab/dns_query.py・dns_fake.py: 問い合わせの組み立て、応答の読み取り（名前の圧縮、A・AAAA・CNAME・HTTPS、TC）、UDP の 1 往復
- handmade の TLS: 環境変数で起動、TLS 1.3 と ALPN、TLS 1.2 でも通る、平文の客は握手で落ちる、片方だけの指定は起動しない
- lab/proxy.py: 許可リストの内と外、absolute-form、CONNECT（TLS を通す）
openssl のコマンドが無いと、TLS を使う試験は飛ばす（証明書をその場で作るため。リポジトリには置かない）。
実行: python3 -I -m unittest discover -s tests -v   （src/Python/wiki-handmade で）
"""

import contextlib
import http.client
import http.server
import os
import pathlib
import re
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
import warnings

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # python -I は cwd を path に入れない

from lab import dns_fake  # noqa: E402
from lab import dns_query as dq  # noqa: E402
from lab import proxy  # noqa: E402

HEADER = bytes.fromhex("1234 8180 0001 0001 0000 0000")  # ID 0x1234、QR=1 RD=1 RA=1、質問 1・答え 1
QNAME = bytes.fromhex("07 6578616d706c65 03 636f6d 00")  # example.com


def question(qtype):
    return QNAME + bytes.fromhex(f"{qtype:04x} 0001")


class DnsBuildTests(unittest.TestCase):
    def test_query_bytes(self):
        # ID 1234、フラグ 0100（RD だけ）、質問 1 つ、example.com の A（型 1）、クラス IN（1）
        self.assertEqual(dq.build_query("example.com", 1, qid=0x1234), bytes.fromhex("1234 0100 0001 0000 0000 0000") + question(1))
        self.assertEqual(dq.build_query("example.com.", 28, qid=1)[2:4], b"\x01\x00")  # 末尾のドットは同じ名前
        self.assertEqual(dq.build_query("example.com", 65, qid=1)[-4:], bytes.fromhex("0041 0001"))  # HTTPS は型 65
        self.assertEqual(dq.build_query("example.com", 1, qid=1, rd=False)[2:4], b"\x00\x00")

    def test_bad_names(self):
        for bad in ("a" * 64 + ".com", "a..com", ".".join(["a" * 63] * 4)):
            with self.assertRaises(ValueError, msg=bad):
                dq.encode_name(bad)
        self.assertEqual(dq.encode_name("."), b"\x00")


class DnsParseTests(unittest.TestCase):
    def test_a_with_compression_pointer(self):
        # 答えの名前は c00c = 先頭から 12 バイト目（質問の example.com）を指す
        msg = HEADER + question(1) + bytes.fromhex("c00c 0001 0001 0000012c 0004 c0000201")
        m = dq.parse_message(msg)
        self.assertEqual((m["id"], m["qr"], m["rd"], m["ra"], m["tc"], m["rcode"]), (0x1234, 1, 1, 1, 0, 0))
        self.assertEqual(m["questions"], [("example.com", 1, 1)])
        self.assertEqual(m["answers"], [("example.com", 1, 1, 300, "192.0.2.1")])

    def test_aaaa(self):
        msg = HEADER + question(28) + bytes.fromhex("c00c 001c 0001 0000003c 0010 20010db8000000000000000000000001")
        self.assertEqual(dq.parse_message(msg)["answers"][0][4], "2001:db8::1")

    def test_cname_then_a_pointer_into_rdata(self):
        # 質問は www.example.com。CNAME の中身は edge + c010（example.com を指す）。次の答えの名前は、その中身（45 バイト目）を指す
        qname = bytes.fromhex("03 777777") + QNAME
        msg = (bytes.fromhex("1234 8180 0001 0002 0000 0000") + qname + bytes.fromhex("0001 0001")
               + bytes.fromhex("c00c 0005 0001 0000003c 0007 04 65646765 c010")
               + bytes.fromhex("c02d 0001 0001 0000003c 0004 c0000202"))  # fmt: skip
        m = dq.parse_message(msg)
        self.assertEqual(m["answers"][0], ("www.example.com", 5, 1, 60, "edge.example.com"))
        self.assertEqual(m["answers"][1], ("edge.example.com", 1, 1, 60, "192.0.2.2"))

    def test_https_record(self):
        # 優先度 1、宛先 "."（00）、alpn=h2,h3（鍵 1、長さ 6、02 h2 02 h3）
        rdata = bytes.fromhex("0001 00 0001 0006 026832 026833")
        msg = HEADER + question(65) + bytes.fromhex(f"c00c 0041 0001 0000012c {len(rdata):04x}") + rdata
        name, rtype, _, _, data = dq.parse_message(msg)["answers"][0]
        self.assertEqual((name, rtype, data), ("example.com", 65, "1 . alpn=h2,h3"))
        self.assertEqual(dq.type_name(65), "HTTPS")
        self.assertEqual(dq.type_name(999), "TYPE999")

    def test_truncated_flag_and_rcode(self):
        msg = bytes.fromhex("1234 8380 0001 0000 0000 0000") + question(1)  # 0x8380 = QR RD RA と TC（0x0200）
        m = dq.parse_message(msg)
        self.assertEqual((m["tc"], m["answers"]), (1, []))
        self.assertIn("TC=1", dq.format_message(m))
        nx = dq.parse_message(bytes.fromhex("1234 8183 0001 0000 0000 0000") + question(1))
        self.assertEqual(nx["rcode"], 3)
        self.assertIn("rcode=NXDOMAIN", dq.format_message(nx))

    def test_broken_messages(self):
        good = HEADER + question(1) + bytes.fromhex("c00c 0001 0001 0000012c 0004 c0000201")
        for bad in (good[:8], good[:-2], good[:-6]):  # 頭が足りない、レコードの中身が足りない
            with self.assertRaises(ValueError):
                dq.parse_message(bad)
        loop = bytes.fromhex("1234 8180 0001 0000 0000 0000") + bytes.fromhex("c00c 0001 0001")  # 12 バイト目の名前が自分を指す
        with self.assertRaises(ValueError):
            dq.parse_message(loop)

    def test_fake_responder_gives_cname_pointer_and_tc(self):
        m = dq.parse_message(dns_fake.respond(dq.build_query("www.example.com", 1, qid=7)))
        self.assertEqual([(r[0], r[1], r[4]) for r in m["answers"]], [("www.example.com", 5, "edge.example.com"), ("edge.example.com", 1, "192.0.2.2")])
        self.assertEqual(dq.parse_message(dns_fake.respond(dq.build_query("big.example.com", 1, qid=7)))["tc"], 1)
        self.assertEqual(dq.parse_message(dns_fake.respond(dq.build_query("nope.example.net", 1, qid=7)))["rcode"], 3)

    def test_udp_round_trip_with_local_responder(self):
        """127.0.0.1 の UDP の応答役に送る。ID が違う応答（偽の返事）は捨てる。"""
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as srv:
            srv.bind(("127.0.0.1", 0))
            srv.settimeout(5)

            def respond():
                data, addr = srv.recvfrom(512)
                real = data[:2] + HEADER[2:] + question(1) + bytes.fromhex("c00c 0001 0001 0000012c 0004 c0000201")
                fake = bytes([data[0] ^ 1]) + real[1:]
                srv.sendto(fake, addr)
                srv.sendto(real, addr)

            t = threading.Thread(target=respond)
            t.start()
            sent, got = dq.query("example.com", 1, "127.0.0.1", srv.getsockname()[1], timeout=5)
            t.join(5)
        self.assertEqual(sent[2:], bytes.fromhex("0100 0001 0000 0000 0000") + question(1))
        self.assertEqual(dq.parse_message(got)["answers"][0][4], "192.0.2.1")


OPENSSL = shutil.which("openssl")


def make_cert(directory):
    """自己署名の証明書と秘密鍵を directory に作る（プランの 9 のコマンド）。リポジトリには置かない。"""
    cert, key = pathlib.Path(directory) / "cert.pem", pathlib.Path(directory) / "key.pem"
    subprocess.run(
        [OPENSSL, "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-days", "1", "-subj", "/CN=localhost",
         "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1", "-keyout", str(key), "-out", str(cert)],
        check=True, capture_output=True,
    )  # fmt: skip
    return str(cert), str(key)


def start(argv, env=None, first="listening on 127.0.0.1:"):
    """子プロセスを起こして、最初の 1 行（待ち受けの報告）を読み、(proc, ポート) を返す。"""
    proc = subprocess.Popen(argv, cwd=ROOT, env=env, stderr=subprocess.PIPE, text=True)
    line = proc.stderr.readline()
    if not line.startswith(first):
        proc.terminate()
        proc.wait(5)
        proc.stderr.close()
        raise AssertionError(line)
    return proc, int(line.split(first)[1].split()[0])


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=5)
    proc.stderr.close()


@unittest.skipUnless(OPENSSL, "openssl のコマンドが無い")
class TlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        cls.cert, cls.key = make_cert(cls.td.name)

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def env(self, **extra):
        e = {k: v for k, v in os.environ.items() if k not in ("HOST", "PORT", "SSLKEYLOGFILE")}
        e.update({"PORT": "0", "WIKI_DB": str(pathlib.Path(self.td.name) / "wiki.db"), **extra})
        return e

    def start_tls(self, **extra):
        proc, port = start([sys.executable, "-m", "handmade"], self.env(HANDMADE_TLS_CERT=self.cert, HANDMADE_TLS_KEY=self.key, **extra))
        self.addCleanup(stop, proc)
        return port

    def client_ctx(self):
        return ssl.create_default_context(cafile=self.cert)  # 検証は有効のまま。信頼するのは作った証明書だけ

    def test_tls13_alpn_and_one_round_trip(self):
        port = self.start_tls()
        ctx = self.client_ctx()
        ctx.set_alpn_protocols(["h2", "http/1.1"])  # h2 を先に並べても、サーバは話せる http/1.1 を選ぶ
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw, ctx.wrap_socket(raw, server_hostname="localhost") as tls:
            self.assertEqual(tls.version(), "TLSv1.3")
            self.assertEqual(tls.selected_alpn_protocol(), "http/1.1")
            tls.sendall(b"GET /healthz HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
            data = b""
            while chunk := tls.recv(4096):
                data += chunk
        self.assertTrue(data.startswith(b"HTTP/1.1 200 OK"), data[:40])
        self.assertIn(b'"framework"', data)

    def test_https_client_library_works(self):
        port = self.start_tls()
        c = http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=self.client_ctx())  # 証明書の SAN に IP:127.0.0.1 がある
        with contextlib.closing(c):
            c.request("GET", "/healthz")
            r = c.getresponse()
            self.assertEqual((r.status, r.read()[:1]), (200, b"{"))

    def test_tls12_is_accepted_and_the_context_floor_is_1_2(self):
        port = self.start_tls()
        ctx = self.client_ctx()
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw, ctx.wrap_socket(raw, server_hostname="localhost") as tls:
            self.assertEqual(tls.version(), "TLSv1.2")
        self.assertEqual(handmade_server().make_tls_context(self.cert, self.key).minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_tls11_client_is_refused_on_the_wire(self):
        port = self.start_tls()
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)  # TLSv1_1 は非推奨の名前
            ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_1
        ctx.set_ciphers("ALL:@SECLEVEL=0")  # 客の側の既定の制限を外す。外さないと、客が自分で断ってしまい、サーバの下限を確かめられない
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw, self.assertRaises(ssl.SSLError):
            ctx.wrap_socket(raw)  # 版が合わず、握手が終わらない（サーバの下限は 1.2）

    def test_untrusted_certificate_is_refused_by_default(self):
        port = self.start_tls()
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw, self.assertRaises(ssl.SSLCertVerificationError):
            ssl.create_default_context().wrap_socket(raw, server_hostname="localhost")  # システムの信頼の一覧に無い

    def test_plain_http_to_tls_port_is_dropped_and_server_keeps_serving(self):
        port = self.start_tls()
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
            s.sendall(b"GET /healthz HTTP/1.1\r\nHost: x\r\n\r\n")
            s.settimeout(5)
            try:
                got = s.recv(4096)
            except ConnectionError:
                got = b""
            self.assertNotIn(b"200 OK", got)  # 平文の応答は返らない
        with contextlib.closing(http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=self.client_ctx())) as c:
            c.request("GET", "/healthz")  # 平文の客が来たあとも、次の客に答える
            self.assertEqual(c.getresponse().status, 200)

    def test_keylog_file_gets_secrets_when_env_is_set(self):
        log = pathlib.Path(self.td.name) / "keys.log"
        port = self.start_tls(SSLKEYLOGFILE=str(log))
        with contextlib.closing(http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=self.client_ctx())) as c:
            c.request("GET", "/healthz")
            c.getresponse().read()
        text = log.read_text()
        self.assertIn("SERVER_HANDSHAKE_TRAFFIC_SECRET", text)  # TLS 1.3 の鍵ログの行（NSS 形式）
        self.assertIn("CLIENT_TRAFFIC_SECRET_0", text)

    def test_keylog_file_is_private(self):
        server = handmade_server()
        fresh, old = pathlib.Path(self.td.name) / "fresh-keys.log", pathlib.Path(self.td.name) / "old-keys.log"
        old.write_text("")
        old.chmod(0o644)  # 前からあるファイル
        mask = os.umask(0o022)  # 緩い umask でも
        try:
            server.make_tls_context(self.cert, self.key, str(fresh))
            server.make_tls_context(self.cert, self.key, str(old))
        finally:
            os.umask(mask)
        for f in (fresh, old):
            self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600, f.name)  # 鍵の秘密は、持ち主しか読めない

    def test_only_one_of_cert_and_key_does_not_start(self):
        p = subprocess.run([sys.executable, "-m", "handmade"], cwd=ROOT, env=self.env(HANDMADE_TLS_CERT=self.cert), capture_output=True, text=True, timeout=10)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("must be set together", p.stderr)


def handmade_server():
    from handmade import server

    return server


class OriginHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"origin saw {self.command} {self.path} via={self.headers.get('Via')} conn={self.headers.get('Connection')}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class ProxyTests(unittest.TestCase):
    def setUp(self):
        self.origin = http.server.ThreadingHTTPServer(("127.0.0.1", 0), OriginHandler)
        t = threading.Thread(target=self.origin.serve_forever)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(self.origin.server_close)
        self.addCleanup(self.origin.shutdown)
        self.oport = self.origin.server_address[1]
        p, self.pport = start([sys.executable, "-I", str(ROOT / "lab" / "proxy.py")], first="proxy listening on 127.0.0.1:")
        self.addCleanup(stop, p)

    def talk(self, raw):
        with socket.create_connection(("127.0.0.1", self.pport), timeout=5) as s:
            s.sendall(raw)
            data = b""
            while chunk := s.recv(4096):
                data += chunk
        return data

    def test_split_target(self):
        self.assertEqual(proxy.split_target("CONNECT", "Localhost:8444"), ("localhost", 8444, None))
        self.assertEqual(proxy.split_target("GET", "http://127.0.0.1:8004/a?b=1"), ("127.0.0.1", 8004, "/a?b=1"))
        self.assertEqual(proxy.split_target("GET", "http://localhost"), ("localhost", 80, "/"))
        self.assertEqual(proxy.split_target("CONNECT", "[::1]:443")[0], "::1")
        for method, bad in (("GET", "/healthz"), ("GET", "https://localhost/"), ("CONNECT", "localhost"), ("CONNECT", "localhost:99999"),
                            ("GET", "http://localhost:0/"), ("GET", "ftp://localhost/")):  # fmt: skip
            with self.assertRaises(ValueError, msg=bad):
                proxy.split_target(method, bad)

    def test_allow_list_is_exact_match(self):
        allow = {"127.0.0.1", "localhost"}
        self.assertTrue(proxy.is_allowed("localhost", allow))
        for host in ("example.com", "evil.localhost", "localhost.example.com", "127.0.0.2", "::1", ""):
            self.assertFalse(proxy.is_allowed(host, allow), host)

    def test_absolute_form_is_forwarded_as_origin_form_with_via(self):
        out = self.talk(f"GET http://127.0.0.1:{self.oport}/x?y=1 HTTP/1.1\r\nHost: 127.0.0.1:{self.oport}\r\nProxy-Connection: Keep-Alive\r\n\r\n".encode())
        self.assertTrue(out.startswith(b"HTTP/1.0 200 OK") or out.startswith(b"HTTP/1.1 200 OK"), out[:30])
        self.assertIn(b"origin saw GET /x?y=1 via=1.1 lab-proxy conn=close", out)  # 対象は /x?y=1 に直り、Via が付き、Connection は close
        self.assertIn(b"Via: 1.1 lab-proxy", out.split(b"\r\n\r\n")[0])  # 応答にも Via

    def test_hosts_outside_allow_list_get_403_without_connecting(self):
        for raw in (b"GET http://example.com/ HTTP/1.1\r\nHost: example.com\r\n\r\n", b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n",
                    b"CONNECT 192.0.2.1:80 HTTP/1.1\r\nHost: x\r\n\r\n", b"GET http://evil.localhost/ HTTP/1.1\r\nHost: x\r\n\r\n"):  # fmt: skip
            self.assertTrue(self.talk(raw).startswith(b"HTTP/1.1 403 Forbidden"), raw)  # 例外は無し。接続を試みる前に断る

    def test_origin_form_and_garbage_are_400_and_dead_origin_is_502(self):
        self.assertTrue(self.talk(b"GET /healthz HTTP/1.1\r\nHost: x\r\n\r\n").startswith(b"HTTP/1.1 400"))
        self.assertTrue(self.talk(b"nonsense\r\n\r\n").startswith(b"HTTP/1.1 400"))
        with socket.socket() as s:  # 閉じた直後のポート（誰も待っていない）
            s.bind(("127.0.0.1", 0))
            dead = s.getsockname()[1]
        self.assertTrue(self.talk(f"GET http://127.0.0.1:{dead}/ HTTP/1.1\r\nHost: x\r\n\r\n".encode()).startswith(b"HTTP/1.1 502"))

    def test_chunked_request_body_is_501(self):
        raw = f"POST http://127.0.0.1:{self.oport}/ HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n".encode()
        self.assertTrue(self.talk(raw).startswith(b"HTTP/1.1 501"))

    def recording_origin(self):
        """1 本の接続を受けて、届いたバイト（頭と、Content-Length のぶんの本文、そのあとの余り）を記録し、200 を返す上流役。(ポート, 記録のリスト)"""
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen()
        got = []

        def run():
            try:
                srv.settimeout(5)
                conn, _ = srv.accept()
            except OSError:
                return
            with conn:
                conn.settimeout(0.25)
                data = b""
                try:
                    while b"\r\n\r\n" not in data:
                        data += conn.recv(4096)
                    m = re.search(rb"(?i)\r\ncontent-length: *(\d+)", data)
                    while m and len(data.split(b"\r\n\r\n", 1)[1]) < int(m[1]):
                        data += conn.recv(4096)
                    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
                    data += conn.recv(4096)  # 余りがあれば、ここで拾う（無ければ timeout まで待って終わる）
                except OSError:
                    pass
                got.append(data)

        t = threading.Thread(target=run)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(srv.close)

        def wake():  # 誰も来なかったときは、accept で待つ側を起こす
            with contextlib.suppress(OSError):
                srv.shutdown(socket.SHUT_RDWR)

        self.addCleanup(wake)
        return srv.getsockname()[1], got

    def test_hop_by_hop_headers_are_not_forwarded(self):
        port, got = self.recording_origin()
        raw = (f"GET http://127.0.0.1:{port}/p?q=1 HTTP/1.1\r\nHost: x\r\nConnection: keep-alive\r\nProxy-Connection: Keep-Alive\r\nKeep-Alive: 5\r\n"
               "Proxy-Authorization: Basic eDp5\r\nVia: 1.0 evil\r\nX-Keep: 1\r\n\r\n").encode()
        self.assertTrue(self.talk(raw).startswith(b"HTTP/1.1 200"))
        head = got[0].decode("latin-1").split("\r\n")
        self.assertEqual(head[0], "GET /p?q=1 HTTP/1.1")  # absolute-form は origin-form に直る
        names = [ln.split(":")[0].lower() for ln in head[1:] if ln]
        for hop in ("proxy-connection", "keep-alive", "proxy-authorization"):
            self.assertNotIn(hop, names)
        self.assertEqual([ln for ln in head if ln.lower().startswith(("connection:", "via:"))], ["Via: 1.1 lab-proxy", "Connection: close"])  # 客のものは消え、自分のものだけ
        self.assertIn("X-Keep: 1", head)  # 区間ごとでないヘッダは通る

    def test_unsafe_requests_are_400_and_nothing_reaches_the_origin(self):
        port, got = self.recording_origin()
        head = f"POST http://127.0.0.1:{port}/ HTTP/1.1\r\nHost: x\r\n"
        for extra in ("X-A: 1\nTransfer-Encoding: chunked\r\n",  # 値の途中の LF の後ろに隠した Transfer-Encoding
                      "X-A: 1\rTransfer-Encoding: chunked\r\n", "X-A: 1\nContent-Length: 5\r\n",
                      "Content-Length: 3\r\nContent-Length: 3\r\n", "Content-Length: 3, 3\r\n", "Content-Length: +3\r\n", "Content-Length: abc\r\n",
                      "Content-Length: " + "9" * 20 + "\r\n", "Content-Length: 3\r\nContent-Length: 4\r\n",
                      "A: b\r\n folded\r\n", "Content-Length : 3\r\n", "no colon\r\n"):  # fmt: skip
            with self.subTest(extra=extra):
                out = self.talk((head + extra + "\r\nabc").encode())
                self.assertTrue(out.startswith(b"HTTP/1.1 400"), out[:40])
        self.assertEqual(got, [])  # 上流へは、つなぎにも来ていない

    def test_body_is_cut_at_content_length(self):
        port, got = self.recording_origin()
        raw = f"POST http://127.0.0.1:{port}/ HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\n\r\nabcGET /evil HTTP/1.1\r\n\r\n".encode()
        self.assertTrue(self.talk(raw).startswith(b"HTTP/1.1 200"))
        self.assertTrue(got[0].endswith(b"\r\n\r\nabc"), got[0])  # 本文のあとの余りは、上流の次の要求にならない

    def test_tunnel_delivers_the_rest_after_one_side_half_closes(self):
        client, p1 = socket.socketpair()
        p2, server = socket.socketpair()
        for sk in (client, p1, p2, server):
            self.addCleanup(sk.close)
        t = threading.Thread(target=proxy.tunnel, args=(p1, p2))
        t.start()
        self.addCleanup(t.join, 5)
        client.settimeout(5)
        server.settimeout(5)
        client.sendall(b"request")
        client.shutdown(socket.SHUT_WR)  # 客は送り終えた。応答はまだ受け取る
        got = b""
        while chunk := server.recv(100):  # 送信の終わり（EOF）が、上流へ伝わる
            got += chunk
        self.assertEqual(got, b"request")
        server.sendall(b"late reply")  # 半閉じのあとに来る応答
        server.shutdown(socket.SHUT_WR)
        got = b""
        while chunk := client.recv(100):  # 全部届き、最後に EOF が来る
            got += chunk
        self.assertEqual(got, b"late reply")

    @unittest.skipUnless(OPENSSL, "openssl のコマンドが無い")
    def test_connect_tunnels_tls_to_the_handmade_server(self):
        with tempfile.TemporaryDirectory() as td:
            cert, key = make_cert(td)
            env = {k: v for k, v in os.environ.items() if k not in ("HOST", "PORT", "SSLKEYLOGFILE")}
            env.update(PORT="0", WIKI_DB=str(pathlib.Path(td) / "wiki.db"), HANDMADE_TLS_CERT=cert, HANDMADE_TLS_KEY=key)
            hproc, hport = start([sys.executable, "-m", "handmade"], env)
            self.addCleanup(stop, hproc)
            with socket.create_connection(("127.0.0.1", self.pport), timeout=5) as s:
                s.sendall(f"CONNECT 127.0.0.1:{hport} HTTP/1.1\r\nHost: 127.0.0.1:{hport}\r\n\r\n".encode())
                head = b""
                while b"\r\n\r\n" not in head:
                    head += s.recv(1)
                self.assertTrue(head.startswith(b"HTTP/1.1 200 Connection Established"), head)
                # トンネルの先と TLS を張る。プロキシは暗号文を写すだけで、中身は見ない
                with ssl.create_default_context(cafile=cert).wrap_socket(s, server_hostname="127.0.0.1") as tls:
                    self.assertEqual(tls.version(), "TLSv1.3")
                    tls.sendall(b"GET /healthz HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                    data = b""
                    while chunk := tls.recv(4096):
                        data += chunk
            self.assertTrue(data.startswith(b"HTTP/1.1 200 OK"))


if __name__ == "__main__":
    unittest.main()
