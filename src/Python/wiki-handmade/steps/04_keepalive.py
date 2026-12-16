"""段 4: 持続接続（keep-alive）と chunked。1 本の接続で複数の要求に答え、本文の長さが先に分からない応答も返す。

段 3 との差: (1) serve が、閉じるまで要求を読み続ける  (2) 要求の chunked を読む（read_chunked）
             (3) 応答の chunked を書く（/chunked）  (4) 接続ごとにスレッド（上限 16）  (5) 待ち時間に、接続が空いている間の制限を足す
動かす:  python3 -I 04_keepalive.py [ポート]     （環境変数 PORT でもよい。0 なら空きポート）
試す:    curl -v http://127.0.0.1:<ポート>/ http://127.0.0.1:<ポート>/info     （接続を使い回す）
         curl -N http://127.0.0.1:<ポート>/chunked
         curl -v -H 'Transfer-Encoding: chunked' -d 'abc' http://127.0.0.1:<ポート>/echo
"""

import os
import re
import socket
import sys
import threading
import time
from email.utils import formatdate

HOST = "127.0.0.1"

MAX_REQUEST_LINE = 8192  # 要求行。RFC 9112 の 3 章は、少なくとも 8000 オクテットを扱うことを推奨する
MAX_HEAD = 16384  # 要求行とヘッダの全体
MAX_BODY = 1 << 20  # 本文（1 MiB）
REQUEST_TIMEOUT = 10  # 1 つの要求を読み切るまでの合計の秒数（recv 1 回ごとではなく合計）
IDLE_TIMEOUT = 5  # 持続接続で、次の要求の最初のバイトを待つ秒数。過ぎたら黙って閉じる
MAX_THREADS = 16  # 同時に扱う接続の数（RAM 7 GB の手元で、スレッドを増やしすぎない）

REASONS = {
    200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed", 408: "Request Timeout",
    413: "Content Too Large", 414: "URI Too Long", 431: "Request Header Fields Too Large",
    500: "Internal Server Error", 501: "Not Implemented", 505: "HTTP Version Not Supported",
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
        # shortcut: buf は bytes で、読むたびに残りをコピーする。1 バイトずつの chunked（1 MiB で 100 万個）では時間が 2 乗に伸びる。handmade/http.py は bytearray にして直した。
        self.buf = b""
        self.deadline = time.monotonic() + REQUEST_TIMEOUT
        self.started = False  # この要求の最初のバイトを受けたか。時間切れで 408 を返すかどうかの判定（頭だけで本文が 0 バイトの要求も 408 にするため）

    def fill(self):
        """バイトを足す。相手が閉じていたら False。制限時間を過ぎたら TimeoutError。"""
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        self.sock.settimeout(left)
        data = self.sock.recv(65536)
        self.buf += data
        return bool(data)

    def read_line(self, limit):
        """CRLF までの 1 行（CRLF は含まない）。chunked のサイズ行とトレーラに使う。"""
        while (i := self.buf.find(b"\r\n")) < 0:
            if len(self.buf) > limit or not self.fill():
                raise HttpError(400, "line too long or cut off")
        line, self.buf = self.buf[:i], self.buf[i + 2 :]
        if len(line) > limit:
            raise HttpError(400, "line too long")
        return line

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
    if not r.buf:  # 持続接続の次の要求。最初のバイトは IDLE_TIMEOUT まで待ち、来たら要求ごとの制限時間を測り直す
        r.deadline = time.monotonic() + IDLE_TIMEOUT
        if not r.fill():
            return None
    r.started = True
    r.deadline = time.monotonic() + REQUEST_TIMEOUT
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
        # shortcut: "chunked" だけ。"gzip, chunked" など他の符号化は 501。4.2 の圧縮と合わせて見直す。
        if version == "HTTP/1.0":
            raise HttpError(400, "Transfer-Encoding is not valid in HTTP/1.0")
        if [t.lower() for t in te] != ["chunked"]:
            raise HttpError(501, "only 'chunked' is supported")
        req.body = read_chunked(r)
    elif cl:
        # shortcut: 同じ値の重複（"5, 5" や 2 行）も 400 にする。RFC 9110 の 8.6 は同じ値ならまとめてよい。4.2 で直す。
        if len(cl) != 1 or not re.fullmatch(r"[0-9]+", cl[0]):
            raise HttpError(400, "invalid Content-Length")  # "+5"・"-1"・"0x5"・空は、int() が受けても不正
        if len(cl[0]) > 15 or int(cl[0]) > MAX_BODY:
            raise HttpError(413, "body too large")
        req.body = r.read_exact(int(cl[0]))
    # shortcut: Expect: 100-continue に応えない（curl は 1 MiB を超える本文で付け、1 秒待って送る）。4.2 で足す。
    # Content-Length も Transfer-Encoding も無い要求は、本文が無い（RFC 9112 の 6.3 の 6）
    return req


def read_chunked(r):
    """chunked の本文を読んで 1 つにつなぐ。形式: 16 進のサイズ [;拡張] CRLF データ CRLF ... 0 CRLF [トレーラ] CRLF"""
    body = b""
    while True:
        size_text = r.read_line(1024).split(b";", 1)[0]  # shortcut: chunk-ext（; 以降）は読み捨てる。使う場面が出たら 4.2 以降で扱う。
        if not re.fullmatch(rb"[0-9A-Fa-f]{1,8}", size_text):  # int(x, 16) は "+5"・"0x5"・"5_0" も受けるので、先に形を見る
            raise HttpError(400, "invalid chunk size")
        size = int(size_text, 16)
        if size == 0:
            break
        if len(body) + size > MAX_BODY:
            raise HttpError(413, "body too large")
        body += r.read_exact(size)
        if r.read_exact(2) != b"\r\n":
            raise HttpError(400, "chunk data not followed by CRLF")
    total = 0
    while line := r.read_line(MAX_HEAD):  # トレーラ（最後のチャンクのあとのヘッダ）。空行まで読み捨てる
        total += len(line)
        if total > MAX_HEAD:
            raise HttpError(431, "trailer too large")  # shortcut: トレーラは捨てる。
    return body


def encode_chunk(piece):
    return b"%x\r\n%s\r\n" % (len(piece), piece)  # サイズは 16 進。空のかたまりは終端（0）と紛れるので、呼ぶ側が飛ばす


def encode_chunked(pieces):
    """バイト列の並びを chunked にする。"""
    return b"".join(encode_chunk(p) for p in pieces if p) + b"0\r\n\r\n"


def handle(req):
    """パスで応答を選ぶ。(状態コード, ヘッダ, 本文) を返す。"""
    path = req.target.split("?", 1)[0]  # shortcut: パーセントエンコーディングを戻さない。ルーターを作る 4.2 で扱う。
    text = {"Content-Type": "text/plain; charset=utf-8"}
    if path == "/":
        allow = ("GET", "HEAD")
        out = b"hello from step 04\n"
    elif path == "/info":  # 解析の結果を見せる
        allow = ("GET", "HEAD")
        lines = [f"method={req.method}", f"target={req.target}", f"version={req.version}"]
        out = ("\n".join(lines + [f"{n}: {v}" for n, v in req.headers]) + "\n").encode()
    elif path == "/chunked":  # 長さを先に言えない応答の例。かたまりを 0.3 秒おきに出す（curl -N で見える）
        allow = ("GET", "HEAD")

        def pieces():
            for i in range(1, 4):
                time.sleep(0.3)
                yield f"piece {i}\n".encode()

        out = pieces()

    elif path == "/echo":
        allow = ("POST",)
        out = req.body
    else:
        return 404, text, b"not found\n"
    if req.method not in allow:
        return 405, {**text, "Allow": ", ".join(allow)}, b"method not allowed\n"
    return 200, text, out


def send_response(conn, req, status, headers, body, keep):
    """応答を書く。body が bytes なら Content-Length、それ以外（かたまりの並び）なら chunked。"""
    lines = [f"HTTP/1.1 {status} {REASONS[status]}", f"Date: {formatdate(usegmt=True)}"]
    lines += [f"{k}: {v}" for k, v in headers.items()]
    chunked = not isinstance(body, bytes)
    if chunked and req is not None and req.version == "HTTP/1.1":
        lines.append("Transfer-Encoding: chunked")  # Content-Length は付けない（付けると密輸の元。RFC 9112 の 6.2）
    else:
        if chunked:  # HTTP/1.0 の客は chunked を知らない。全部つないで長さを付ける
            body = b"".join(body)
        lines.append(f"Content-Length: {len(body)}")  # 付け忘れると、持続接続では客が本文の終わりを知れず待ち続ける
    if not keep:
        lines.append("Connection: close")
    head_only = req is not None and req.method == "HEAD"
    conn.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
    if head_only:
        return
    if isinstance(body, bytes):
        conn.sendall(body)
    else:
        for piece in body:
            if piece:
                conn.sendall(encode_chunk(piece))
        conn.sendall(b"0\r\n\r\n")


def serve(conn):
    r = Reader(conn)
    try:
        while True:  # 持続接続: 閉じるまで、次の要求を読む
            try:
                req = read_request(r)
            except HttpError as e:
                print(f"error {e.status}: {e}", file=sys.stderr, flush=True)
                body = f"{e.status} {REASONS[e.status]}: {e}\n".encode()
                send_response(conn, None, e.status, {"Content-Type": "text/plain; charset=utf-8"}, body, keep=False)
                return  # 枠が壊れた接続は閉じる。続きを読むと、本文の境目が分からない
            if req is None:
                return
            r.started = False  # 読み終えた
            status, headers, body = handle(req)
            tokens = {t.strip().lower() for v in req.all("connection") for t in v.split(",")}
            # shortcut: 1 接続あたりの要求の数に上限が無い。使い続ける客が 1 つのスレッドを占める。4.2 で上限を付ける。
            keep = req.version == "HTTP/1.1" and "close" not in tokens
            print(f"{req.method} {req.target} {status}", file=sys.stderr, flush=True)
            send_response(conn, req, status, headers, body, keep)
            if not keep:
                return
    except TimeoutError:
        if r.started:  # 最初のバイトが来たあとで止まった要求だけ 408 を返す（頭だけで本文が 0 バイトでも）。空いていただけの接続は黙って閉じる
            send_response(conn, None, 408, {}, b"request timeout\n", keep=False)
    except ConnectionError:
        pass  # 相手が先に切った
    except Exception as e:  # 想定外の失敗でスレッドごと消えないように
        print(f"internal error: {e!r}", file=sys.stderr, flush=True)
        send_response(conn, None, 500, {}, b"internal server error\n", keep=False)
    finally:
        conn.close()


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8004"))
    server.bind((HOST, port))
    server.listen()
    print(f"listening on {HOST}:{server.getsockname()[1]}", flush=True)
    slots = threading.BoundedSemaphore(MAX_THREADS)

    def run(conn):
        try:
            serve(conn)
        finally:
            slots.release()

    while True:
        slots.acquire()  # 16 本が使用中なら、ここで待つ。新しい接続は OS の待ち行列（backlog）に積まれる
        conn, _ = server.accept()
        threading.Thread(target=run, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
