"""4.5 の観察用の ASGI アプリ。どの版の HTTP で来ても同じ応答を返し、来た版を本文に書く。

- `/`              すぐ返す
- `/delay/<ミリ秒>` 待ってから返す（多重化の観察。上限 2000）
- ほか             404
起動は Hypercorn（README.md）。用語集 Wiki の実装ではないので app.toml は置かない。
"""

import asyncio
import re


async def app(scope, receive, send):
    if scope["type"] == "lifespan":
        while (await receive())["type"] == "lifespan.startup":
            await send({"type": "lifespan.startup.complete"})
        await send({"type": "lifespan.shutdown.complete"})
        return
    if scope["type"] != "http":
        return
    path = scope["path"]
    delay = re.fullmatch(r"/delay/([0-9]{1,4})", path)
    if delay:
        await asyncio.sleep(min(int(delay[1]), 2000) / 1000)
    status = 200 if delay or path == "/" else 404
    body = f"http_version={scope['http_version']} scheme={scope['scheme']} path={path}\n".encode()
    headers = [(b"content-type", b"text/plain; charset=utf-8"), (b"content-length", str(len(body)).encode())]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})
