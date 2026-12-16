"""学習用のフォワードプロキシ（4.4。標準ライブラリだけ）。absolute-form の要求と CONNECT を通す。

    python3 -I lab/proxy.py --port 8008
    curl -x http://127.0.0.1:8008 http://127.0.0.1:8004/healthz                       # absolute-form
    curl -x http://127.0.0.1:8008 --cacert cert.pem https://localhost:8444/healthz    # CONNECT のあとに TLS

**オープンプロキシにしない。** 待ち受けは 127.0.0.1 だけ（変えるオプションは無い）。中継先は許可リスト（既定は 127.0.0.1・localhost）に
載ったホストだけで、それ以外は接続を試みる前に 403 を返す。許可リストは --allow で足せるが、足したホストへの通信は自分の責任で。
"""

import argparse
import re
import selectors
import socket
import sys
import threading

HOST = "127.0.0.1"
DEFAULT_ALLOW = ("127.0.0.1", "localhost")
MAX_HEAD = 16384
MAX_THREADS = 16
IDLE = 30  # トンネルで、どちらからも来ない秒数。過ぎたら閉じる
VIA = "1.1 lab-proxy"  # RFC 9110 の 7.6.3: 転送する側は、要求と応答に Via を足す


def split_target(method, target):
    """要求の対象から (ホスト, ポート, 中継先に送る origin-form) を取り出す。形式が合わなければ ValueError。"""
    if method == "CONNECT":  # authority-form: host:port（RFC 9112 の 3.2.3）
        m = re.fullmatch(r"(\[[0-9a-fA-F:]+\]|[A-Za-z0-9.-]+):([0-9]{1,5})", target)
        if not m:
            raise ValueError("CONNECT needs host:port")
        host, port, path = m[1], int(m[2]), None
    else:  # absolute-form: http://host[:port]/path（RFC 9112 の 3.2.2）。https:// は CONNECT で通すもので、ここでは扱わない
        m = re.fullmatch(r"http://(\[[0-9a-fA-F:]+\]|[A-Za-z0-9.-]+)(?::([0-9]{1,5}))?(/[^\s]*)?", target)
        if not m:
            raise ValueError("this is a proxy: send an absolute-form http:// target")
        host, port, path = m[1], int(m[2] or 80), m[3] or "/"
    if not 0 < port < 65536:
        raise ValueError("bad port")
    return host.strip("[]").lower(), port, path


def is_allowed(host, allow):
    return host in allow  # 名前の完全一致だけ。接尾辞やワイルドカードは使わない（evil.localhost のような名前を通さない）


def read_head(sock):
    buf = b""
    while b"\r\n\r\n" not in buf:
        if len(buf) > MAX_HEAD:
            raise ValueError("header too large")
        data = sock.recv(4096)
        if not data:
            raise ValueError("cut off")
        buf += data
    head, _, rest = buf.partition(b"\r\n\r\n")
    return head, rest


def reply(sock, status, reason, body=""):
    data = body.encode()
    sock.sendall(f"HTTP/1.1 {status} {reason}\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)


def tunnel(a, b, rest=b""):
    """両方向にバイトを写す。中身は見ない（TLS なら暗号文のまま）。どちらかが閉じるか、IDLE 秒来なければ終わり。"""
    if rest:
        b.sendall(rest)
    sel = selectors.DefaultSelector()
    sel.register(a, selectors.EVENT_READ, b)
    sel.register(b, selectors.EVENT_READ, a)
    try:
        while events := sel.select(IDLE):
            for key, _ in events:
                data = key.fileobj.recv(65536)
                if not data:
                    return
                key.data.sendall(data)
    finally:
        sel.close()


def forward_http(client, upstream, head, rest, path):
    """absolute-form の要求を origin-form に直して送り、応答を返す。Connection: close で 1 往復だけ（持続接続を扱わない）。"""
    lines = head.decode("latin-1").split("\r\n")
    method, _, version = lines[0].split(" ")
    out = [f"{method} {path} {version}"]
    for line in lines[1:]:
        name = line.partition(":")[0].strip().lower()
        if name in ("connection", "proxy-connection", "keep-alive", "proxy-authorization", "via"):  # 区間ごとのヘッダ。次へ渡さない
            continue
        if name == "transfer-encoding":
            raise NotImplementedError("chunked request bodies")  # shortcut: Content-Length の本文だけ。chunked は 501 にする
        out.append(line)
    out += [f"Via: {VIA}", "Connection: close"]
    upstream.sendall(("\r\n".join(out) + "\r\n\r\n").encode("latin-1") + rest)
    # 要求の本文の残りを送る（Content-Length のぶん）
    need = sum(int(v) for n, _, v in (ln.partition(":") for ln in lines[1:]) if n.strip().lower() == "content-length") - len(rest)
    while need > 0:
        data = client.recv(min(need, 65536))
        if not data:
            break
        upstream.sendall(data)
        need -= len(data)
    resp_head, resp_rest = read_head(upstream)
    client.sendall(resp_head + f"\r\nVia: {VIA}\r\n\r\n".encode() + resp_rest)
    tunnel_one_way(upstream, client)


def tunnel_one_way(src, dst):
    while data := src.recv(65536):
        dst.sendall(data)


def handle(client, allow, log):
    client.settimeout(IDLE)
    try:
        try:
            head, rest = read_head(client)
            method, target, version = head.split(b"\r\n")[0].decode("latin-1").split(" ")
        except (ValueError, OSError):
            reply(client, 400, "Bad Request", "bad request\n")
            return
        try:
            host, port, path = split_target(method, target)
        except ValueError as e:
            log(f"{method} {target} -> 400 {e}")
            reply(client, 400, "Bad Request", f"{e}\n")
            return
        if not is_allowed(host, allow):  # 接続の前に断る。許可リストの外へは、1 パケットも出さない
            log(f"{method} {target} -> 403 host not allowed")
            reply(client, 403, "Forbidden", f"{host} is not in the allow-list\n")
            return
        try:
            upstream = socket.create_connection((host, port), timeout=5)
        except OSError as e:
            log(f"{method} {target} -> 502 {e}")
            reply(client, 502, "Bad Gateway", f"cannot connect to {host}:{port}\n")
            return
        with upstream:
            upstream.settimeout(IDLE)
            if method == "CONNECT":
                log(f"CONNECT {target} -> tunnel")
                client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                tunnel(client, upstream, rest)
            else:
                log(f"{method} {target} -> forward")
                try:
                    forward_http(client, upstream, head, rest, path)
                except NotImplementedError as e:
                    reply(client, 501, "Not Implemented", f"{e}\n")
    except (OSError, ValueError):
        pass  # 相手が先に切った、応答の頭が壊れていた、など。学習用なので黙って閉じる
    finally:
        client.close()


def serve(srv, allow, log=lambda m: print(m, file=sys.stderr, flush=True)):
    slots = threading.BoundedSemaphore(MAX_THREADS)

    def work(c):
        try:
            handle(c, allow, log)
        finally:
            slots.release()

    while True:
        slots.acquire()
        conn, _ = srv.accept()
        threading.Thread(target=work, args=(conn,), daemon=True).start()


def main(argv=None):
    ap = argparse.ArgumentParser(description="学習用のフォワードプロキシ。127.0.0.1 だけで待ち、許可リストのホストへだけ中継する")
    ap.add_argument("--port", type=int, default=0, help="待ち受けのポート（0 は空いている番号）")
    ap.add_argument("--allow", action="append", default=[], metavar="HOST", help=f"許可リストに足すホスト名（既定は {', '.join(DEFAULT_ALLOW)}）。完全一致")
    a = ap.parse_args(argv)
    allow = {h.lower() for h in (*DEFAULT_ALLOW, *a.allow)}
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, a.port))
    srv.listen()
    print(f"proxy listening on {HOST}:{srv.getsockname()[1]} (allow: {', '.join(sorted(allow))})", file=sys.stderr, flush=True)
    serve(srv, allow)


if __name__ == "__main__":
    main()
