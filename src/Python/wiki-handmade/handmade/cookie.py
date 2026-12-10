"""Cookie の発行（Set-Cookie の 1 行を作る）と、届いた Cookie ヘッダの読み取り。RFC 6265 の 4.1（Set-Cookie）・4.2（Cookie）と、6265bis の 4.1.2.7（SameSite）・4.1.3（接頭辞）。

作るときに値を検査する。ユーザーの入力をそのまま値に入れると、CR・LF・`;` が入って、ヘッダが割れたり、属性が差し込まれたりする（server.send_response も CR・LF を拒む）。
"""

import re

from .http import TOKEN

COOKIE_VALUE = re.compile(r"[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]*")  # RFC 6265 の cookie-octet（空白・DQUOTE・カンマ・セミコロン・バックスラッシュ・制御文字を除く）
PATH_VALUE = re.compile(r"/[\x20-\x3a\x3c-\x7e]*")  # / で始まり、制御文字と ; を含まない（4.1.1 の path-value）
DOMAIN_VALUE = re.compile(r"[A-Za-z0-9]([A-Za-z0-9.\-]*[A-Za-z0-9])?")
SAMESITE = ("Strict", "Lax", "None")


def make_cookie(name, value, *, max_age=None, path=None, domain=None, secure=False, httponly=False, samesite=None):
    """Set-Cookie の値（"名前=値; 属性; ..." の文字列）。規則に反すれば ValueError。"""
    if not TOKEN.fullmatch(name):
        raise ValueError("invalid cookie name")
    if not COOKIE_VALUE.fullmatch(value):
        raise ValueError("invalid cookie value (percent-encode it first)")
    if max_age is not None and (isinstance(max_age, bool) or not isinstance(max_age, int)):
        raise ValueError("Max-Age must be an integer")
    if path is not None and not PATH_VALUE.fullmatch(path):
        raise ValueError("invalid Path")
    if domain is not None and not DOMAIN_VALUE.fullmatch(domain):
        raise ValueError("invalid Domain")
    if samesite is not None and samesite not in SAMESITE:
        raise ValueError("SameSite must be Strict, Lax or None")
    if samesite == "None" and not secure:
        raise ValueError("SameSite=None requires Secure")  # ブラウザは Secure の無い SameSite=None を拒む（MDN の Set-Cookie）
    lower = name.lower()  # 接頭辞は大文字小文字を区別しない（6265bis の 4.1.3）
    if lower.startswith("__host-") and not (secure and path == "/" and domain is None):
        raise ValueError("__Host- requires Secure, Path=/ and no Domain")
    if lower.startswith("__secure-") and not secure:
        raise ValueError("__Secure- requires Secure")
    parts = [f"{name}={value}"]
    if max_age is not None:
        parts.append(f"Max-Age={max_age}")
    if path is not None:
        parts.append(f"Path={path}")
    if domain is not None:
        parts.append(f"Domain={domain}")
    if secure:
        parts.append("Secure")
    if httponly:
        parts.append("HttpOnly")
    if samesite is not None:
        parts.append(f"SameSite={samesite}")
    return "; ".join(parts)


def parse_cookie_header(values):
    """Cookie ヘッダの値（行ごとの文字列のリスト）を [(名前, 値)] にする。"; " で区切り、最初の "=" で分ける。同じ名前は、届いた順に全部残す。
    shortcut: 値を囲む DQUOTE は外さない。"=" の無い部分（ブラウザによっては、名前が空の Cookie として送る）は読み捨てる。
    """
    out = []
    for part in "; ".join(values).split(";"):
        name, eq, value = part.strip().partition("=")
        if eq and name:
            out.append((name, value))
    return out
