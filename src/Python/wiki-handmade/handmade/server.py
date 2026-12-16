"""ソケットと接続の扱い。受け付けて、接続ごとのスレッドで「要求を読む → ハンドラ → 応答を書く」を繰り返す。

ハンドラは `Request -> Response` の関数（ミドルウェアの鎖の頭）。HTTP の文面（枠）はここと http.py だけが知っている。
"""

import os
import re
import socket
import ssl
import sys
import threading
from email.utils import formatdate

from .http import REASONS, REQUEST_TIMEOUT, HttpError, Reader, Request, Response, read_request

MAX_THREADS = 16  # 同時に扱う接続の数（RAM 7 GB の手元で、スレッドを増やしすぎない）
MAX_REQUESTS_PER_CONNECTION = 100  # 1 本の接続で答える要求の数。使い続ける客が 1 つのスレッドを占め続けないように


def send_response(conn, req, resp, keep):
    """応答を書く。Content-Length は本文の長さから付ける（付け忘れると、持続接続では客が本文の終わりを知れず待つ）。"""
    status = resp.status
    lines = [f"HTTP/1.1 {status} {REASONS[status]}", f"Date: {formatdate(usegmt=True)}"]
    lines += [f"{k}: {v}" for k, v in resp.headers.items()]
    lines += [f"Set-Cookie: {c}" for c in resp.cookies]  # 同じ名前の行を、値ごとに 1 行ずつ出す
    if any(re.search(r"[\r\n\x00]", line) for line in lines):
        # 値に CR・LF が入ると、そこでヘッダが割れて、別のヘッダや応答が差し込まれる（応答分割）。作る側で防ぐが、最後の砦としてここでも拒む
        raise ValueError("CR, LF or NUL in a response header")
    if status != 304 and status != 204:  # 304 と 204 は本文が無い。長さの行も付けない（RFC 9110 の 8.6）
        lines.append(f"Content-Length: {len(resp.body)}")
    if not keep:
        lines.append("Connection: close")
    out = ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1")
    if not (req is not None and req.method == "HEAD") and status not in (304, 204):  # HEAD は頭だけ（長さは GET と同じ）
        out += resp.body
    conn.sendall(out)  # 頭と本文を 1 回で送る。2 回に分けると、Nagle と遅延 ACK が重なって 40 ミリ秒ほど待たされることがある


def text_response(status, message):
    return Response(status, f"{status} {REASONS[status]}: {message}\n".encode(), {"Content-Type": "text/plain; charset=utf-8"})


def serve(conn, handler):
    r = Reader(conn)
    try:
        for n in range(MAX_REQUESTS_PER_CONNECTION):  # 持続接続: 閉じるまで、次の要求を読む
            try:
                req = read_request(r)
            except HttpError as e:
                print(f"error {e.status}: {e}", file=sys.stderr, flush=True)
                send_response(conn, None, text_response(e.status, str(e)), keep=False)
                return  # 枠が壊れた接続は閉じる。続きを読むと、本文の境目が分からない
            if req is None:
                return
            r.started = False  # 読み終えた。ここから先の時間切れ（応答を書く間など）は、要求の途中ではない
            try:
                resp = handler(req)
            except Exception as e:  # ミドルウェアの catch_errors が先に受けるので、ここまで来るのは鎖の外の失敗
                print(f"internal error: {e!r}", file=sys.stderr, flush=True)
                resp = text_response(500, "internal server error")
            tokens = {t.strip().lower() for v in req.all("connection") for t in v.split(",")}
            keep = req.version == "HTTP/1.1" and "close" not in tokens and n + 1 < MAX_REQUESTS_PER_CONNECTION
            send_response(conn, req, resp, keep)
            if not keep:
                return
    except TimeoutError:
        if r.started:  # 最初のバイトが来たあとで止まった要求だけ 408 を返す（頭だけで本文が 0 バイトでも）。空いていただけの接続は黙って閉じる
            send_response(conn, None, text_response(408, "request timeout"), keep=False)
    except ConnectionError:
        pass  # 相手が先に切った
    except Exception as e:  # 想定外の失敗でスレッドごと消えないように
        print(f"internal error: {e!r}", file=sys.stderr, flush=True)
    finally:
        conn.close()


def make_tls_context(certfile, keyfile, keylog=None):
    """TLS の設定（4.4）。TLS 1.2 未満は受けない（1.3 が使えれば 1.3 になる）。ALPN は http/1.1 だけ（h2 は話せないので名乗らない）。
    keylog は鍵ログ（NSS 形式）の書き先。Wireshark で復号するための観察用で、鍵の秘密が出る。"""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certfile, keyfile)
    ctx.set_alpn_protocols(["http/1.1"])
    if keylog:
        fd = os.open(keylog, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)  # 先に 0600 で作る。OpenSSL に任せると umask 次第（0644 など）で、鍵の秘密が他人に読める
        os.fchmod(fd, 0o600)  # 前からあるファイルも 0600 にする
        os.close(fd)
        ctx.keylog_filename = keylog
    return ctx


def listen(host, port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen()
    return server


def run(server, handler, tls=None):
    """受け付けを繰り返す（戻らない）。接続ごとに 1 本のスレッド、同時に MAX_THREADS 本まで。
    tls（SSLContext）があれば、各接続を TLS で包む。握手は接続のスレッドで行う（握手の途中で止まる客が、受け付けを止めないように）。"""
    slots = threading.BoundedSemaphore(MAX_THREADS)

    def work(conn):
        try:
            if tls:
                try:
                    conn.settimeout(REQUEST_TIMEOUT)
                    conn = tls.wrap_socket(conn, server_side=True, do_handshake_on_connect=False)
                    conn.do_handshake()
                except OSError as e:  # ssl.SSLError も TimeoutError もここ。平文で来た客・版が合わない客・握手の途中で切った客
                    print(f"tls handshake failed: {e!r}", file=sys.stderr, flush=True)
                    conn.close()
                    return
            serve(conn, handler)
        finally:
            slots.release()

    while True:
        slots.acquire()  # 使い切ったら、新しい接続は OS の待ち行列（backlog）に積まれる
        conn, _ = server.accept()
        threading.Thread(target=work, args=(conn,), daemon=True).start()
