"""段 3: 要求を解析して、メソッドとパスで応答を変える。不正な要求には 400 などを返す。

段 2 との差: (1) Reader が「空行まで」「n バイト」を読む  (2) read_request が要求行・ヘッダ・本文を取り出す
             (3) 大きさの上限と読み込みの制限時間  (4) handle がパスで応答を選ぶ  (5) 1 要求ごとに閉じる（持続接続は段 4）
動かす:  python3 -I 03_parse.py [ポート]     （環境変数 PORT でもよい。0 なら空きポート）
試す:    curl -v http://127.0.0.1:<ポート>/info
         curl -v -d 'abc' http://127.0.0.1:<ポート>/echo
         printf 'GET / HTTP/1.1\r\nHost: x\r\n\r\n' | nc 127.0.0.1 <ポート>
"""

import os
import re
import socket
import sys
import time
from email.utils import formatdate

HOST = "127.0.0.1"

MAX_REQUEST_LINE = 8192  # 要求行。RFC 9112 の 3 章は、少なくとも 8000 オクテットを扱うことを推奨する
MAX_HEAD = 16384  # 要求行とヘッダの全体
MAX_BODY = 1 << 20  # 本文（1 MiB）
REQUEST_TIMEOUT = 10  # 1 つの要求を読み切るまでの合計の秒数（recv 1 回ごとではなく合計）

REASONS = {
    200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed", 408: "Request Timeout",
    413: "Content Too Large", 414: "URI Too Long", 431: "Request Header Fields Too Large",
    501: "Not Implemented", 505: "HTTP Version Not Supported",
}  # fmt: skip
TOKEN = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")  # RFC 9110 の 5.6.2。メソッド名とヘッダ名の文字


class HttpError(Exception):
    """要求が不正（または扱えない）。status の応答を返して接続を閉じる。"""

    def __init__(self, status, message=""):
        super().__init__(message)
        self.status = status


class Reader:
    """ソケットから「空行まで」「n バイト」を読む。受け取りすぎた分は buf に残る。"""

    def __init__(self, sock):
        self.sock = sock
        self.buf = b""
        self.deadline = time.monotonic() + REQUEST_TIMEOUT
        self.started = False  # 最初のバイトを受けたか。時間切れで 408 を返すかどうかの判定（頭だけで本文が 0 バイトの要求も 408 にするため）

    def fill(self):
        """バイトを足す。相手が閉じていたら False。制限時間を過ぎたら TimeoutError。"""
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        self.sock.settimeout(left)
        data = self.sock.recv(65536)
        self.started = self.started or bool(data)
        self.buf += data
        return bool(data)

    def read_exact(self, n):
        while len(self.buf) < n:
            if not self.fill():
                raise HttpError(400, "body cut off")
        data, self.buf = self.buf[:n], self.buf[n:]
        return data


class Request:
    def __init__(self, method, target, version, headers, body):
        self.method, self.target, self.version, self.headers, self.body = method, target, version, headers, body

    def all(self, name):
        return [v for n, v in self.headers if n == name]  # 名前は小文字にしてある（ヘッダ名は大文字小文字を区別しない）


def read_request(r):
    """1 つの要求を読んで Request を返す。何も来ないうちに閉じられたら None。不正なら HttpError。"""
    while (end := r.buf.find(b"\r\n\r\n")) < 0:  # 要求の頭は、空行（CRLF CRLF）で終わる
        if b"\r\n" not in r.buf and len(r.buf) > MAX_REQUEST_LINE:
            raise HttpError(414, "request line too long")
        if len(r.buf) > MAX_HEAD:
            raise HttpError(431, "header section too large")
        if not r.fill():
            if r.buf:
                raise HttpError(400, "request cut off")
            return None
    if end > MAX_HEAD:
        raise HttpError(431, "header section too large")
    head, r.buf = r.buf[:end], r.buf[end + 4 :]
    lines = head.split(b"\r\n")
    if any(b"\r" in line or b"\n" in line for line in lines):
        raise HttpError(400, "bare CR or LF")  # 行末は CRLF だけ。LF だけの行を許すと、相手によって解釈が割れる

    # --- 要求行: method SP request-target SP HTTP-version（RFC 9112 の 3 章）---
    if len(lines[0]) > MAX_REQUEST_LINE:
        raise HttpError(414, "request line too long")
    try:
        parts = lines[0].decode("ascii").split(" ")
    except UnicodeDecodeError:
        raise HttpError(400, "non-ASCII request line") from None
    if len(parts) != 3 or not TOKEN.fullmatch(parts[0]):
        raise HttpError(400, "malformed request line")
    method, target, version = parts
    if not re.fullmatch(r"HTTP/[0-9]\.[0-9]", version):
        raise HttpError(400, "malformed HTTP version")
    if version not in ("HTTP/1.0", "HTTP/1.1"):
        raise HttpError(505, "only HTTP/1.0 and HTTP/1.1")  # curl --http2-prior-knowledge の前置き（PRI * HTTP/2.0）もここ
    # shortcut: origin-form（/ で始まる）だけ。absolute-form・authority-form・* は 400 にする。プロキシを作る 4.4 で足す。
    if not target.startswith("/") or re.search(r"[\x00-\x20\x7f]", target):
        raise HttpError(400, "unsupported request-target")

    # --- ヘッダ: name ":" OWS value OWS（RFC 9112 の 5 章）---
    headers = []
    for line in lines[1:]:
        if line[:1] in (b" ", b"\t"):
            raise HttpError(400, "obsolete line folding")  # 前の行の続き。受け入れると、相手との解釈の差になる
        name, colon, value = line.partition(b":")
        if not colon or not TOKEN.fullmatch(name.decode("latin-1")):  # 名前と ":" の間の空白もここで落ちる（5.1 は 400 を求める）
            raise HttpError(400, "malformed header line")
        if b"\x00" in value:
            raise HttpError(400, "NUL in header value")
        headers.append((name.decode("latin-1").lower(), value.strip(b" \t").decode("latin-1")))
    if version == "HTTP/1.1" and [n for n, _ in headers].count("host") != 1:
        raise HttpError(400, "exactly one Host header required")  # RFC 9112 の 3.2 は、Host が無い 1.1 の要求を 400 にせよと言う

    # --- 本文の長さ（RFC 9112 の 6 章）---
    req = Request(method, target, version, headers, b"")
    cl, te = req.all("content-length"), req.all("transfer-encoding")
    if cl and te:
        # 要求の密輸（request smuggling）の入口。RFC 9112 の 6.1 は「拒んでよい」と言う。通すなら TE を優先して必ず閉じる。
        raise HttpError(400, "both Content-Length and Transfer-Encoding")
    if te:
        raise HttpError(501, "Transfer-Encoding is not supported in step 3")  # 段 4 で chunked に対応する
    if cl:
        # shortcut: 同じ値の重複（"5, 5" や 2 行）も 400 にする。RFC 9110 の 8.6 は同じ値ならまとめてよい。4.2 で直す。
        if len(cl) != 1 or not re.fullmatch(r"[0-9]+", cl[0]):
            raise HttpError(400, "invalid Content-Length")  # "+5"・"-1"・"0x5"・空は、int() が受けても不正
        if len(cl[0]) > 15 or int(cl[0]) > MAX_BODY:
            raise HttpError(413, "body too large")
        req.body = r.read_exact(int(cl[0]))
    # Content-Length も Transfer-Encoding も無い要求は、本文が無い（RFC 9112 の 6.3 の 6）
    return req


def handle(req):
    """パスで応答を選ぶ。(状態コード, ヘッダ, 本文) を返す。"""
    path = req.target.split("?", 1)[0]  # shortcut: パーセントエンコーディングを戻さない。ルーターを作る 4.2 で扱う。
    text = {"Content-Type": "text/plain; charset=utf-8"}
    if path == "/":
        allow = ("GET", "HEAD")
        out = b"hello from step 03\n"
    elif path == "/info":  # 解析の結果を見せる
        allow = ("GET", "HEAD")
        lines = [f"method={req.method}", f"target={req.target}", f"version={req.version}"]
        out = ("\n".join(lines + [f"{n}: {v}" for n, v in req.headers]) + "\n").encode()
    elif path == "/echo":
        allow = ("POST",)
        out = req.body
    else:
        return 404, text, b"not found\n"
    if req.method not in allow:
        return 405, {**text, "Allow": ", ".join(allow)}, b"method not allowed\n"
    return 200, text, out


def build_response(status, headers, body, head_only=False):
    lines = [f"HTTP/1.1 {status} {REASONS[status]}", f"Date: {formatdate(usegmt=True)}"]
    lines += [f"{k}: {v}" for k, v in headers.items()]
    lines += [f"Content-Length: {len(body)}", "Connection: close"]  # 1 要求ごとに閉じる。持続接続は段 4
    return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + (b"" if head_only else body)


def serve(conn):
    r = Reader(conn)
    try:
        req = read_request(r)
        if req is None:
            return
        status, headers, body = handle(req)
        print(f"{req.method} {req.target} {status}", file=sys.stderr, flush=True)
        conn.sendall(build_response(status, headers, body, head_only=req.method == "HEAD"))
    except HttpError as e:
        print(f"error {e.status}: {e}", file=sys.stderr, flush=True)
        body = f"{e.status} {REASONS[e.status]}: {e}\n".encode()
        conn.sendall(build_response(e.status, {"Content-Type": "text/plain; charset=utf-8"}, body))
    except TimeoutError:
        if r.started:  # 最初のバイトが来たあとで止まった要求だけ 408 を返す（頭だけで本文が 0 バイトでも）。何も送らない接続は黙って閉じる
            conn.sendall(build_response(408, {}, b"request timeout\n"))


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8003"))
    server.bind((HOST, port))
    server.listen()
    print(f"listening on {HOST}:{server.getsockname()[1]}", flush=True)
    # shortcut: 1 接続ずつ処理する。遅い客が全体を止める（REQUEST_TIMEOUT が最悪の待ち時間）。段 4 でスレッドにする。
    while True:
        conn, _ = server.accept()
        with conn:
            try:
                serve(conn)
            except ConnectionError:
                pass  # 相手が先に切った


if __name__ == "__main__":
    main()
