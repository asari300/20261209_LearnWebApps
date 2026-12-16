"""要求と応答の型、要求の解析、Accept の交渉。steps/04_keepalive.py（4.1）の部品を写して整えたもの（steps/ は import しない）。"""

import re
import time
from urllib.parse import parse_qs

MAX_REQUEST_LINE = 8192  # 要求行。RFC 9112 の 3 章は、少なくとも 8000 オクテットを扱うことを推奨する
MAX_HEAD = 16384  # 要求行とヘッダの全体
MAX_BODY = 1 << 20  # 本文（1 MiB）
REQUEST_TIMEOUT = 10  # 1 つの要求を読み切るまでの合計の秒数（recv 1 回ごとではなく合計）
IDLE_TIMEOUT = 5  # 持続接続で、次の要求の最初のバイトを待つ秒数。過ぎたら黙って閉じる

REASONS = {
    100: "Continue", 200: "OK", 204: "No Content", 304: "Not Modified", 400: "Bad Request", 403: "Forbidden", 404: "Not Found",
    405: "Method Not Allowed", 406: "Not Acceptable", 408: "Request Timeout", 413: "Content Too Large",
    414: "URI Too Long", 417: "Expectation Failed", 422: "Unprocessable Content",
    431: "Request Header Fields Too Large", 500: "Internal Server Error", 501: "Not Implemented",
    505: "HTTP Version Not Supported",
}  # fmt: skip
TOKEN = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")  # RFC 9110 の 5.6.2。メソッド名とヘッダ名の文字


class HttpError(Exception):
    """要求が不正（または扱えない）、あるいはハンドラが「この状態で返したい」と言う例外。

    解析の失敗はサーバが直接 status の応答にして接続を閉じる。ハンドラの中の HttpError は、ミドルウェア（catch_errors）が応答にする。
    """

    def __init__(self, status, message="", headers=None):
        super().__init__(message)
        self.status = status
        self.headers = headers or {}


class Request:
    def __init__(self, method, target, version, headers, body=b""):
        self.method, self.target, self.version, self.headers, self.body = method, target, version, headers, body
        self.path, _, qs = target.partition("?")  # パーセントエンコーディングは、ルータが 1 区間ずつ戻す
        self.query = parse_qs(qs, keep_blank_values=True)
        self.params = {}  # ルータが入れる経路の引数
        self.state = {}  # ミドルウェアからハンドラへ渡す入れ物（DB の接続など）

    def all(self, name):
        return [v for n, v in self.headers if n == name]  # 名前は小文字にしてある（ヘッダ名は大文字小文字を区別しない）

    def header(self, name, default=None):
        values = self.all(name)
        return ", ".join(values) if values else default  # 同じ名前の行は、カンマでつなげる（RFC 9110 の 5.3）

    def arg(self, name):
        return self.query.get(name, [None])[0]


class Response:
    """本文は bytes。ヘッダは dict で、名前は正規の綴り（Content-Type など）で持つ。
    Set-Cookie だけは dict に入れず、cookies（Set-Cookie の値の文字列のリスト）に入れる。同じ名前の行を複数出す必要があるのは、このヘッダだけだから
    （ほかのヘッダは、同じ名前の行をカンマでつなげて 1 行にできる。Set-Cookie は値にカンマを含みうるので、つなげない）。server.send_response が 1 つずつ 1 行にする。
    shortcut: 本文は全部メモリに置く（bytes だけ）。4.1 の chunked の応答を出す道は持たない。大きな応答や逐次の出力が要る章で足す。
    """

    def __init__(self, status=200, body=b"", headers=None):
        self.status, self.body, self.headers = status, body, dict(headers or {})
        self.cookies = []


class Reader:
    """ソケットから「空行まで」「n バイト」を読む。受け取りすぎた分は buf に残る。"""

    def __init__(self, sock):
        self.sock = sock
        self.buf = bytearray()  # bytes にすると、細切れの chunked で「足すたびに全部コピー」が 2 乗になる
        self.deadline = time.monotonic() + REQUEST_TIMEOUT
        self.started = False  # この要求の最初のバイトを受けたか。時間切れで 408 を返すかどうかの判定（read_request が立て、serve が下ろす）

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
        line = bytes(self.buf[:i])
        del self.buf[: i + 2]
        if len(line) > limit:
            raise HttpError(400, "line too long")
        return line

    def read_exact(self, n):
        while len(self.buf) < n:
            if not self.fill():
                raise HttpError(400, "body cut off")
        data = bytes(self.buf[:n])
        del self.buf[:n]
        return data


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
    head = bytes(r.buf[:end])
    del r.buf[: end + 4]
    if head.startswith(b"\r\n"):
        head = head[2:]  # 要求行の前の空行は 1 つだけ読み捨てる（RFC 9112 の 2.2 の SHOULD）。2 つ以上は、空の要求行になって 400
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
        raise HttpError(505, "only HTTP/1.0 and HTTP/1.1")
    # shortcut: origin-form（/ で始まる）だけ。absolute-form・authority-form・* は 400 にする（プロキシ lab/proxy.py は別の解析を持つ）。
    # RFC 9112 の 3.2.2 は、サーバは absolute-form も受けなければならない（MUST）と言う。このサーバはそれを満たさない。
    if not target.startswith("/") or re.search(r"[\x00-\x20\x7f]", target):
        raise HttpError(400, "unsupported request-target")

    # --- ヘッダ: name ":" OWS value OWS（RFC 9112 の 5 章）---
    headers = []
    for line in lines[1:]:
        if line[:1] in (b" ", b"\t"):
            raise HttpError(400, "obsolete line folding")  # 前の行の続き。受け入れると、相手との解釈の差になる
        name, colon, value = line.partition(b":")
        if not colon or not TOKEN.fullmatch(name.decode("latin-1")):  # 名前と ":" の間の空白もここで落ちる
            raise HttpError(400, "malformed header line")
        if b"\x00" in value:
            raise HttpError(400, "NUL in header value")
        headers.append((name.decode("latin-1").lower(), value.strip(b" \t").decode("latin-1")))
    if version == "HTTP/1.1" and [n for n, _ in headers].count("host") != 1:
        raise HttpError(400, "exactly one Host header required")

    # --- 本文の長さ（RFC 9112 の 6 章）---
    req = Request(method, target, version, headers)
    cl, te = req.all("content-length"), req.all("transfer-encoding")
    if cl and te:
        # 要求の密輸（request smuggling）の入口。RFC 9112 の 6.1 は「拒んでよい」と言う。
        raise HttpError(400, "both Content-Length and Transfer-Encoding")
    if te:
        # shortcut: "chunked" だけ。"gzip, chunked" など他の符号化は 501。要求の本文の圧縮は扱わない（応答の gzip は middleware）。
        if version == "HTTP/1.0":
            raise HttpError(400, "Transfer-Encoding is not valid in HTTP/1.0")
        if [t.lower() for t in te] != ["chunked"]:
            raise HttpError(501, "only 'chunked' is supported")
        _expect_continue(r, req)
        req.body = read_chunked(r)
    elif cl:
        # 同じ値の重複（"5, 5" や 2 行）は 1 つにまとめる。値が違えば 400（RFC 9110 の 8.6）
        values = {x.strip() for v in cl for x in v.split(",")}
        if len(values) != 1 or not re.fullmatch(r"[0-9]+", next(iter(values))):
            raise HttpError(400, "invalid Content-Length")  # "+5"・"-1"・"0x5"・空は、int() が受けても不正
        n = next(iter(values))
        if len(n) > 15 or int(n) > MAX_BODY:
            raise HttpError(413, "body too large")
        if int(n):
            _expect_continue(r, req)
        req.body = r.read_exact(int(n))
    # Content-Length も Transfer-Encoding も無い要求は、本文が無い（RFC 9112 の 6.3 の 7）
    return req


def _expect_continue(r, req):
    """Expect: 100-continue。本文を送る前に「続けてよい」を待つ客（curl は 1 MiB を超える本文で付ける）に、先に 100 を返す。"""
    expects = [t.strip().lower() for v in req.all("expect") for t in v.split(",") if t.strip()]
    if not expects or req.version != "HTTP/1.1":  # 1.0 の客の Expect は無視する
        return
    if expects != ["100-continue"]:
        raise HttpError(417, "unknown expectation")
    if len(r.buf) == 0:  # 本文がもう届いていれば、待っている客はいない
        r.sock.sendall(b"HTTP/1.1 100 Continue\r\n\r\n")


def read_chunked(r):
    """chunked の本文を読んで 1 つにつなぐ。形式: 16 進のサイズ [;拡張] CRLF データ CRLF ... 0 CRLF [トレーラ] CRLF"""
    body = bytearray()
    while True:
        size_text = r.read_line(1024).split(b";", 1)[0]  # shortcut: chunk-ext（; 以降）は読み捨てる。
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
    return bytes(body)


# ---------------------------------------------------------------- ヘッダの値の解釈


def parse_accept(value):
    """Accept や Accept-Encoding の値を [(範囲, q)] にする。q は重み（RFC 9110 の 12.5.1）で 0〜1 に収める。読めなければ 1 とみなす（このコードの選択）。"""
    out = []
    for item in value.split(","):
        rng, *params = [p.strip() for p in item.split(";")]
        if not rng:
            continue
        q = 1.0
        for p in params:
            k, _, v = p.partition("=")
            if k.strip().lower() == "q":
                try:
                    q = min(max(float(v), 0.0), 1.0)
                except ValueError:
                    q = 1.0
        out.append((rng.lower(), q))
    return out


def negotiate(accept, offers):
    """Accept の値と、サーバが出せる型の並び（好みの順）から、使う型を 1 つ選ぶ。選べなければ None（406 にする）。

    RFC 9110 の 12.5.1: 範囲ごとの q を、最も細かく当たる範囲（text/html > text/* > */*）で決める。q が最大の型を選び、同点はサーバの並びの先。
    ヘッダが無ければ、客はどれでもよい（先頭の型）。q=0 は「受け付けない」。
    """
    if accept is None:
        return offers[0]
    ranges = parse_accept(accept)
    best, best_q = None, 0.0
    for offer in offers:
        main = offer.split("/")[0]
        q = None
        for specificity in (offer, main + "/*", "*/*"):  # 細かい範囲が先
            hit = [qq for rng, qq in ranges if rng == specificity]
            if hit:
                q = hit[0]
                break
        if q and q > best_q:  # 厳密に大きいときだけ入れ替える。同点は並びの先が残る
            best, best_q = offer, q
    return best


def accepts_coding(accept_encoding, coding):
    """Accept-Encoding が coding（gzip など）を受け付けるか。ヘッダが無いときは受け付けない扱い（無圧縮で返す）。"""
    if accept_encoding is None:
        return False
    ranges = dict(parse_accept(accept_encoding))
    if coding in ranges:
        return ranges[coding] > 0
    return ranges.get("*", 0.0) > 0
