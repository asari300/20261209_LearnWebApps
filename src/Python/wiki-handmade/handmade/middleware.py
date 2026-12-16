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


def add_vary(resp, name):
    """Vary に名前を足す（内側が Accept などで付けた分は残す。同じ名前を 2 度書かない）。"""
    vary = [v.strip() for v in resp.headers.get("Vary", "").split(",") if v.strip()]
    if name.lower() not in [v.lower() for v in vary]:
        resp.headers["Vary"] = ", ".join(vary + [name])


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
    add_vary(resp, "Accept-Encoding")
    if accepts_coding(req.header("accept-encoding"), "gzip"):
        resp.body = gzip.compress(resp.body, compresslevel=6, mtime=0)
        resp.headers["Content-Encoding"] = "gzip"
    return resp


ORIGIN = re.compile(r"https?://[A-Za-z0-9.\-]+(:[0-9]{1,5})?")  # scheme://host[:port]。パスも末尾の / も付けない（ブラウザが送る Origin の形）


def cors(origins=(), methods=("GET", "HEAD", "POST"), headers=("Content-Type",), max_age=60, credentials=False):
    """CORS（WHATWG Fetch の 3.3）。許可するオリジンの一覧（既定は空 = 何も許さない）にある Origin だけに、応答の読み取りを許すヘッダを付ける。

    - Origin の付いた要求（単純要求）: 内側の応答に Access-Control-Allow-Origin（要求の Origin をそのまま。一覧に "*" があるときだけ "*"）を付ける。
      一覧に無い Origin には CORS のヘッダを付けない。要求は処理される（CORS は、ブラウザが「読ませるか」を決めるもので、サーバが「処理するか」を決めるものではない）。
    - プリフライト（OPTIONS で Access-Control-Request-Method 付き）: 内側を呼ばずにここで答える。オリジン・メソッド・ヘッダがすべて許されたときだけ 204、それ以外は 403（CORS のヘッダなし）。
    - credentials=True なら Access-Control-Allow-Credentials: true を付ける。"*" との組み合わせは、設定の時点で ValueError（Fetch 3.3.5: 資格情報つきでは "*" を受け付けない）。
    - Vary: Origin。応答が Origin によって変わるので、"*" だけのとき以外は、許す・許さないにかかわらず付ける。
    shortcut: Access-Control-Expose-Headers は出さない（JS が読めるのは安全な応答ヘッダだけ）。プリフライトの結果の Vary（Access-Control-Request-*）は付けない。オリジンは完全一致だけ（ワイルドカードのサブドメインなし）。
    """
    origins = list(origins)
    for o in origins:
        if o != "*" and not ORIGIN.fullmatch(o):
            raise ValueError(f"not an origin (scheme://host[:port]): {o!r}")
    if credentials and "*" in origins:
        raise ValueError("'*' cannot be combined with credentials")
    wildcard = "*" in origins
    allowed_headers = {h.lower() for h in headers}

    def mw(req, call_next):
        origin = req.header("origin")
        if not origins:  # 設定が空なら、何もしない
            return call_next(req)
        if origin is None:  # CORS の要求でない（同じオリジンの読み込み、curl など）。ただし応答は Origin の有無で変わるので、Vary は付ける
            resp = call_next(req)
            if not wildcard:
                add_vary(resp, "Origin")
            return resp
        allow = "*" if wildcard else (origin if origin in origins else None)
        want = req.header("access-control-request-method")
        if req.method == "OPTIONS" and want is not None:  # プリフライト
            asked = {h.strip().lower() for h in req.header("access-control-request-headers", "").split(",") if h.strip()}
            if allow and want in methods and asked <= allowed_headers:
                resp = Response(204, b"", {"Access-Control-Allow-Methods": ", ".join(methods),
                                           "Access-Control-Allow-Headers": ", ".join(headers), "Access-Control-Max-Age": str(max_age)})
            else:
                resp = Response(403, b"CORS preflight not allowed\n", {"Content-Type": "text/plain; charset=utf-8"})
                allow = None
        else:
            resp = call_next(req)
        if allow:
            resp.headers["Access-Control-Allow-Origin"] = allow
            if credentials:
                resp.headers["Access-Control-Allow-Credentials"] = "true"
        if not wildcard:
            add_vary(resp, "Origin")
        return resp

    return mw
