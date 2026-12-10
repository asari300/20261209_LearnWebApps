"""段 1: エコーサーバ。TCP の受け付けと、バイト列の読み書きだけ（HTTP はまだ無い）。

動かす:  python3 -I 01_echo.py [ポート]     （環境変数 PORT でもよい。0 なら空きポート）
試す:    nc 127.0.0.1 <ポート>               （打った行がそのまま返る）
"""

import os
import socket
import sys

HOST = "127.0.0.1"  # 外へ出さない。0.0.0.0 にしない
PORT = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8001"))

# socket() -> bind() -> listen() -> accept() が、サーバの受け付けの 4 手
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 再起動のとき TIME_WAIT で bind が失敗しないように
server.bind((HOST, PORT))
server.listen()
print(f"listening on {HOST}:{server.getsockname()[1]}", flush=True)

# shortcut: 1 接続ずつ処理する。つないだまま黙る客がいると、ほかの客が待たされる。段 4 でスレッドにする。
while True:
    conn, addr = server.accept()
    with conn:
        while True:
            data = conn.recv(4096)  # TCP はバイトの流れ。1 回の recv が、相手の 1 回の send と一致する保証は無い
            if not data:  # 空のバイト列 = 相手が閉じた
                break
            conn.sendall(data)  # send は一部しか送らないことがある。sendall は全部送る
