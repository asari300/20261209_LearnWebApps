"""HTTP/2 のフレームを 1 枚ずつ表示する小さな客。127.0.0.1 の平文のポートに h2c（事前の知識）でつなぎ、
渡したパスを 1 本の接続で同時に頼む。

    uv run --locked python -I frames.py 8080 /delay/300 /delay/100 /

`>` は客が送ったフレーム、`<` はサーバから来たフレーム。HEADERS の length は HPACK で圧縮したあとのバイト数。
"""

import socket
import ssl
import sys

from h2.config import H2Configuration
from h2.connection import H2Connection
from h2.events import ConnectionTerminated, DataReceived, ResponseReceived, StreamEnded, StreamReset
from hyperframe.frame import Frame

PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"


def show(direction, buf, out):
    """buf（bytearray）から、そろったフレームを取り出して表示する。"""
    if buf.startswith(PREFACE):
        out(f"{direction} connection preface {PREFACE!r}")
        del buf[: len(PREFACE)]
    while len(buf) >= 9:
        frame, length = Frame.parse_frame_header(memoryview(bytes(buf[:9])))
        if len(buf) < 9 + length:
            return
        flags = ",".join(sorted(frame.flags)) or "-"
        out(f"{direction} {type(frame).__name__.removesuffix('Frame'):<12} stream={frame.stream_id} length={length:<3} flags={flags}")
        del buf[: 9 + length]


def fetch(sock, paths, out=lambda line: None):
    """sock（平文か、ALPN で h2 に決まった TLS）の 1 本の接続で paths を同時に頼む。
    返すのは、応答が終わった順の [(path, ヘッダの dict, 本文)]。"""
    conn = H2Connection(H2Configuration(client_side=True, header_encoding="utf-8"))
    sent, received = bytearray(), bytearray()

    def flush():
        data = conn.data_to_send()
        if data:
            sock.sendall(data)
            sent.extend(data)
            show(">", sent, out)

    conn.initiate_connection()
    streams = {}
    for path in paths:
        stream_id = conn.get_next_available_stream_id()
        conn.send_headers(stream_id, [
            (":method", "GET"),
            (":scheme", "https" if isinstance(sock, ssl.SSLSocket) else "http"),
            (":authority", "localhost"),
            (":path", path),
            ("user-agent", "frames.py"),
        ], end_stream=True)  # fmt: skip
        streams[stream_id] = [path, {}, b""]
    flush()
    done = []
    while len(done) < len(paths):
        data = sock.recv(65535)
        if not data:
            raise ConnectionError("server closed the connection")
        received.extend(data)
        show("<", received, out)
        for event in conn.receive_data(data):
            if isinstance(event, ResponseReceived):
                streams[event.stream_id][1] = dict(event.headers)
            elif isinstance(event, DataReceived):
                streams[event.stream_id][2] += event.data
                conn.acknowledge_received_data(event.flow_controlled_length, event.stream_id)
            elif isinstance(event, StreamEnded):
                done.append(tuple(streams[event.stream_id]))
            elif isinstance(event, (StreamReset, ConnectionTerminated)):
                raise ConnectionError(repr(event))
        flush()
    conn.close_connection()
    flush()
    return done


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: frames.py PORT PATH...")
    with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=10) as sock:
        done = fetch(sock, sys.argv[2:], print)
    for path, headers, body in done:
        print(f"done {path}: {headers[':status']} {body.decode().strip()}")


if __name__ == "__main__":
    main()
