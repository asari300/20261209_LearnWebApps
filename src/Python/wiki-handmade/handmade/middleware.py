"""ミドルウェア: `(req, call_next) -> Response` の関数。call_next(req) で内側（次のミドルウェアか、ルータ）を呼ぶ。

呼ぶ前が「行き」、呼んだあとが「帰り」。chain([a, b, c], endpoint) は a が一番外側で、行きは a → b → c → endpoint、帰りは逆。
応答を作り直して返す（etag の 304）、内側を呼ばずに返す、例外を応答にする（catch_errors）、なども同じ形で書ける。
"""

import gzip
import hashlib
import re
import sys
import time
import traceback

from .http import HttpError, Response, accepts_coding


def chain(middlewares, endpoint):
    handler = endpoint
    for mw in reversed(middlewares):
        handler = _wrap(mw, handler)
    return handler


def _wrap(mw, nxt):
    return lambda req: mw(req, nxt)


def access_log(write=lambda line: print(line, file=sys.stderr, flush=True)):
    """1 行: メソッド 対象 状態 本文のバイト数 ミリ秒。例外は通す（catch_errors より外側に置くと、500 も記録される）。"""

    def mw(req, call_next):
        start = time.monotonic()
        resp = call_next(req)
        write(f"{req.method} {req.target} {resp.status} {len(resp.body)}B {(time.monotonic() - start) * 1000:.1f}ms")
        return resp

    return mw


def catch_errors(render):
    """HttpError と、想定外の例外を応答にする。render(req, status, headers) -> Response は、アプリが画面の形を決める。"""

    def mw(req, call_next):
        try:
            return call_next(req)
        except HttpError as e:
            return render(req, e.status, e.headers)
        except Exception:
            traceback.print_exc()  # 利用者には詳細を見せず、記録だけに残す
            return render(req, 500, {})

    return mw


def _etag_list(value):
    """If-None-Match の値から、検証子（W/ を取った "…"）の集合を取り出す。* はそのまま。"""
    return {t[2:] if t.startswith("W/") else t for t in re.findall(r'(?:W/)?"[^"]*"|\*', value)}


def conditional(req, call_next):
    """ETag と条件つき GET。200 の本文のハッシュを ETag にし、If-None-Match が当たれば、本文なしの 304 に替える（RFC 9110 の 13.1.2、15.4.5）。

    ETag は、実際に送るバイト列（圧縮のあと）のハッシュ。符号化ごとに表現が違うので、強い検証子も別になる（RFC 9110 の 8.8.3.3。gzip より外側に置く理由）。
    shortcut: 304 でも、内側で本文を作り、圧縮してからハッシュを取る（CPU を使う）。本文を作るのが重くなったら、更新の印（版や更新時刻）から ETag を作る。
    """
    resp = call_next(req)
    if req.method not in ("GET", "HEAD") or resp.status != 200:
        return resp
    resp.headers.setdefault("ETag", '"' + hashlib.sha256(resp.body).hexdigest()[:20] + '"')
    inm = req.header("if-none-match")
    if inm is not None:
        tags = _etag_list(inm)
        # If-None-Match は弱い比較（W/ の有無を無視する）。* は「何か 1 つでも表現があれば」
        if "*" in tags or resp.headers["ETag"].removeprefix("W/") in tags:
            keep = ("ETag", "Cache-Control", "Vary", "Content-Location")  # 304 は、200 なら付けたはずのこれらを繰り返す（15.4.5）
            return Response(304, b"", {k: v for k, v in resp.headers.items() if k in keep})
    return resp


GZIP_MIN = 256  # これより小さい本文は圧縮しない（ヘッダと CPU の分で得にならない）
COMPRESSIBLE = ("text/", "application/json", "application/problem+json", "image/svg+xml")


def gzip_response(req, call_next):
    """Accept-Encoding に gzip があるとき、テキスト系の本文を gzip にする。

    Vary: Accept-Encoding は、圧縮の対象になりうる応答には、この要求が gzip を求めたかにかかわらず付ける（共有のキャッシュが、
    圧縮した版を gzip を話せない客に渡さないため。RFC 9111 の 4.1）。mtime=0 にして、同じ本文からは同じバイト列になるようにする（ETag が安定する）。
    """
    resp = call_next(req)
    ctype = resp.headers.get("Content-Type", "")
    if resp.status != 200 or "Content-Encoding" in resp.headers or not ctype.startswith(COMPRESSIBLE) or len(resp.body) < GZIP_MIN:
        return resp
    vary = [v.strip() for v in resp.headers.get("Vary", "").split(",") if v.strip()]  # 内側が Accept などで付けた分は残す
    if "Accept-Encoding" not in vary:
        resp.headers["Vary"] = ", ".join(vary + ["Accept-Encoding"])
    if accepts_coding(req.header("accept-encoding"), "gzip"):
        resp.body = gzip.compress(resp.body, compresslevel=6, mtime=0)
        resp.headers["Content-Encoding"] = "gzip"
    return resp
