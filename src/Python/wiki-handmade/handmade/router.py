"""ルータ: (メソッド, パスのパターン) を、ハンドラと経路の引数に結びつける。

パターンは `/terms/{slug}` の形。`{名前}` は `/` を含まない 1 区間に当たり、パーセントエンコーディングを戻した値が req.params に入る。
先に登録した経路が先に当たる（`/terms/new` を `/terms/{slug}` より先に置く）。
"""

import re
from urllib.parse import unquote

from .http import HttpError


class Router:
    def __init__(self):
        self.routes = []  # (method, pattern, regex, handler)

    def add(self, method, pattern, handler):
        # re.escape してから、エスケープされた {name} を名前つきグループに戻す
        regex = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^/]+)", re.escape(pattern))
        self.routes.append((method, pattern, re.compile(regex), handler))

    def get(self, pattern, handler):
        self.add("GET", pattern, handler)

    def resolve(self, method, path):
        """(ハンドラ, 引数) を返す。パスが無ければ 404、パスはあるがメソッドが違えば 405（Allow つき）を HttpError で投げる。"""
        allowed = []
        for m, _, regex, handler in self.routes:
            hit = regex.fullmatch(path)
            if not hit:
                continue
            # HEAD は GET と同じ経路で答える（本文を付けないのはサーバ。RFC 9110 の 9.3.2）
            if m == method or (m == "GET" and method == "HEAD"):
                return handler, {k: unquote(v) for k, v in hit.groupdict().items()}
            allowed.append(m)
        if allowed:
            allow = sorted(set(allowed) | ({"HEAD"} if "GET" in allowed else set()))
            raise HttpError(405, "method not allowed", {"Allow": ", ".join(allow)})
        raise HttpError(404, "not found")

    def __call__(self, req):
        handler, req.params = self.resolve(req.method, req.path)
        return handler(req)
