"""Hypercorn を 127.0.0.1 の空きポートで起こし、h1・h2・h2c・h3 で同じ応答が返ることを見る。外へは出ない。

客は curl に頼らない（CI の curl は HTTP/3 に対応しているとは限らない）。h1 は http.client、h2 は frames.fetch（h2 ライブラリ）、
h3 は aioquic（hypercorn[h3] の依存）。証明書は openssl コマンドで一時フォルダに作る。openssl が無ければ全部飛ばす。
実行: uv run --locked python -I -m unittest discover -s tests   （src/Python/proto-lab-h2h3 で）
"""

import asyncio
import http.client
import pathlib
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest

from aioquic.asyncio.client import connect
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived
from aioquic.quic.configuration import QuicConfiguration

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # python -I は cwd を path に入れない

import frames  # noqa: E402


class H3Client(QuicConnectionProtocol):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.h3 = H3Connection(self._quic)
        self.responses, self.waiting, self.done = {}, {}, []

    def quic_event_received(self, event):
        for e in self.h3.handle_event(event):
            if isinstance(e, HeadersReceived):
                self.responses[e.stream_id][1] = {k.decode(): v.decode() for k, v in e.headers}
            elif isinstance(e, DataReceived):
                self.responses[e.stream_id][2] += e.data
            else:
                continue
            if e.stream_ended:
                self.done.append(tuple(self.responses[e.stream_id]))
                self.waiting[e.stream_id].set_result(None)

    def get(self, path):
        stream_id = self._quic.get_next_available_stream_id()
        self.responses[stream_id] = [path, {}, b""]
        self.waiting[stream_id] = asyncio.get_running_loop().create_future()
        self.h3.send_headers(stream_id, [(b":method", b"GET"), (b":scheme", b"https"), (b":authority", b"localhost"), (b":path", path.encode())], end_stream=True)
        self.transmit()
        return self.waiting[stream_id]


@unittest.skipUnless(shutil.which("openssl"), "openssl コマンドが無い")
class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.cert, key = f"{tmp.name}/cert.pem", f"{tmp.name}/key.pem"
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-days", "1",
             "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1", "-keyout", key, "-out", cls.cert],
            check=True, capture_output=True,
        )  # fmt: skip
        server = subprocess.Popen(
            [sys.executable, "-m", "hypercorn", "--workers", "0", "--certfile", cls.cert, "--keyfile", key,
             "--bind", "127.0.0.1:0", "--insecure-bind", "127.0.0.1:0", "--quic-bind", "127.0.0.1:0", "app:app"],
            cwd=ROOT, stderr=subprocess.PIPE, text=True,
        )  # fmt: skip
        cls.addClassCleanup(cls.stop, server)
        watchdog = threading.Timer(30, server.kill)  # 起動の行が出ないときに、readline で止まり続けない
        watchdog.start()
        ports, log = {}, ""
        while len(ports) < 3:
            line = server.stderr.readline()
            if not line:
                raise RuntimeError(f"hypercorn did not start:\n{log}")
            log += line
            m = re.search(r"Running on (https?)://127\.0\.0\.1:(\d+)( \(QUIC\))?", line)
            if m:
                ports["quic" if m[3] else m[1]] = int(m[2])
        watchdog.cancel()
        cls.ports = ports
        cls.context = ssl.create_default_context(cafile=cls.cert)

    @staticmethod
    def stop(server):
        server.terminate()
        try:
            server.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.communicate()

    def tls(self, alpn):
        context = ssl.create_default_context(cafile=self.cert)
        context.set_alpn_protocols([alpn])
        raw = socket.create_connection(("127.0.0.1", self.ports["https"]), timeout=10)
        sock = context.wrap_socket(raw, server_hostname="localhost")
        self.addCleanup(sock.close)
        self.assertEqual(sock.selected_alpn_protocol(), alpn)
        return sock

    def test_http11_over_tls(self):
        conn = http.client.HTTPSConnection("localhost", self.ports["https"], context=self.context, timeout=10)
        self.addCleanup(conn.close)
        conn.request("GET", "/")
        r = conn.getresponse()
        self.assertEqual(r.read(), b"http_version=1.1 scheme=https path=/\n")
        self.assertEqual(r.getheader("alt-svc"), f'h3=":{self.ports["quic"]}"; ma=3600')

    def test_h2_is_multiplexed_on_one_connection(self):
        done = frames.fetch(self.tls("h2"), ["/delay/500", "/"])
        self.assertEqual([path for path, _, _ in done], ["/", "/delay/500"])  # 後から頼んだ速い方が先に終わる
        self.assertEqual(done[0][2], b"http_version=2 scheme=https path=/\n")
        self.assertEqual(done[0][1]["alt-svc"], f'h3=":{self.ports["quic"]}"; ma=3600')

    def test_cleartext_h2c_and_http11(self):
        with socket.create_connection(("127.0.0.1", self.ports["http"]), timeout=10) as sock:
            [(_, headers, body)] = frames.fetch(sock, ["/nothing"])
        self.assertEqual((headers[":status"], body), ("404", b"http_version=2 scheme=http path=/nothing\n"))
        conn = http.client.HTTPConnection("127.0.0.1", self.ports["http"], timeout=10)
        self.addCleanup(conn.close)
        conn.request("GET", "/")
        self.assertEqual(conn.getresponse().read(), b"http_version=1.1 scheme=http path=/\n")

    def test_h3_is_multiplexed_on_one_connection(self):
        async def run():
            config = QuicConfiguration(is_client=True, alpn_protocols=H3_ALPN, server_name="localhost")
            config.load_verify_locations(self.cert)
            async with connect("127.0.0.1", self.ports["quic"], configuration=config, create_protocol=H3Client) as client:
                await asyncio.gather(client.get("/delay/500"), client.get("/"))
                return client.done

        done = asyncio.run(asyncio.wait_for(run(), 10))
        self.assertEqual([path for path, _, _ in done], ["/", "/delay/500"])
        self.assertEqual((done[0][1][":status"], done[0][2]), ("200", b"http_version=3 scheme=https path=/\n"))


if __name__ == "__main__":
    unittest.main()
