"""各実装のトップ（/）を撮って src/assets/thumbs/<id>.png に書く（`mise run portal:thumbs`。撮った画像はコミットする。CI では撮らない）。

kind = "static" は build の出力 dist/ を配り、ほかは start を PORT つきで起動する。待ち受けは 127.0.0.1 だけ。
起動できないものは飛ばして一覧を出す（失敗にはしない）。
"""

import functools
import os
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.request
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

PORTAL = Path(__file__).resolve().parents[1]
ROOT = PORTAL.parents[2]
sys.path.insert(0, str(ROOT / "spec" / "wiki"))
from run import free_port, stop  # noqa: E402  起動と停止は契約テストの実行器と同じにする


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(app_dir, app):
    """起動して URL を渡し、抜けるときに止める。起動できなければ RuntimeError。"""
    with tempfile.TemporaryDirectory(prefix="shoot-") as tmp:
        port = free_port()
        env = dict(os.environ, PORT=str(port), HOST="127.0.0.1", WIKI_DB=f"{tmp}/wiki.db",
                   WIKI_SEED=str(ROOT / "spec" / "wiki" / "seed.json"))
        if app.get("build") and subprocess.run(app["build"], shell=True, cwd=app_dir, env=env).returncode != 0:
            raise RuntimeError("build に失敗した")
        if app["kind"] == "static":
            handler = functools.partial(Quiet, directory=str(app_dir / "dist"))
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    yield f"http://127.0.0.1:{server.server_port}/"
                finally:
                    server.shutdown()
            return
        url = f"http://127.0.0.1:{port}/"
        proc = subprocess.Popen(app["start"], shell=True, cwd=app_dir, env=env, stdout=subprocess.DEVNULL,
                                start_new_session=True)
        try:
            deadline = time.monotonic() + 60
            while True:
                if proc.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("起動しなかった")
                try:
                    urllib.request.urlopen(url, timeout=2).close()
                    break
                except OSError:
                    time.sleep(0.2)
            yield url
        finally:
            stop(proc)


def main():
    out = PORTAL / "src" / "assets" / "thumbs"
    out.mkdir(parents=True, exist_ok=True)
    skipped = []
    with sync_playwright() as p:
        # WSL2 の headless では、この 2 つが無いと screenshot がタイムアウトした（2026-12-23）
        browser = p.chromium.launch(args=["--disable-gpu", "--disable-software-rasterizer"])
        page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=0.5)
        for toml in sorted((ROOT / "src").glob("*/*/app.toml")):
            app = tomllib.loads(toml.read_text(encoding="utf-8"))
            try:
                with serve(toml.parent, app) as url:
                    page.goto(url)
                    png = out / f"{app['id']}.png"
                    page.screenshot(path=png)
                    print(f"{png.relative_to(ROOT)}: {png.stat().st_size} バイト", flush=True)
            except RuntimeError as e:
                skipped.append(f"{app['id']}: {e}")
        browser.close()
    print("飛ばしたもの:", "、".join(skipped) or "なし")


if __name__ == "__main__":
    main()
