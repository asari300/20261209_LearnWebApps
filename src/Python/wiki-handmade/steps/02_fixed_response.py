"""段 2: 何を聞かれても同じ HTTP/1.1 の応答を返す。要求は「空行まで」読んで捨てる。

段 1 との差: 受けた中身を返す代わりに、固定のバイト列を返す。要求の終わり（空行）まで読む。
動かす:  python3 -I 02_fixed_response.py [ポート]     （環境変数 PORT でもよい。0 なら空きポート）
試す:    curl -v http://127.0.0.1:<ポート>/
"""

import os
import socket
import sys

HOST = "127.0.0.1"
PORT = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8002"))

BODY = b"hello from step 02\n"
# 応答は「状態行 CRLF ヘッダ行 CRLF ... CRLF(空行) 本文」。行末は LF でなく CRLF（RFC 9112 の 2.1）
# shortcut: Date ヘッダが無い（RFC 9110 の 6.6.1 は、時計のあるサーバに付けることを求める）。段 3 で付ける。
RESPONSE = (
    b"HTTP/1.1 200 OK\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"Content-Length: " + str(len(BODY)).encode() + b"\r\n"
    b"Connection: close\r\n"  # 1 回答えたら閉じる。持続接続は段 4
    b"\r\n" + BODY
)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen()
print(f"listening on {HOST}:{server.getsockname()[1]}", flush=True)

# shortcut: 1 接続ずつ処理する。段 4 でスレッドにする。
while True:
    conn, addr = server.accept()
    with conn:
        conn.settimeout(5)  # 何も送らない客に永久に付き合わない
        buf = b""
        try:
            # 要求の終わりは、空行（CRLF CRLF）。TCP は区切りを持たないので、見つかるまで読み足す
            while b"\r\n\r\n" not in buf:
                data = conn.recv(4096)
                if not data:
                    break
                buf += data
                # shortcut: 上限が無い。空行を送らずに送り続ける客に、メモリを際限なく使う。段 3 で上限を付ける。
            if b"\r\n\r\n" in buf:
                conn.sendall(RESPONSE)  # shortcut: 要求の中身（メソッド・パス・本文）を見ていない。段 3 で解析する。
        except (TimeoutError, ConnectionError):
            pass
