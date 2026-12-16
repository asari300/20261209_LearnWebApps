"""契約テストの実行器（標準ライブラリだけ。`python3 -I spec/wiki/run.py …`）。

  run.py test <dir>   <dir>/app.toml を読み、実装を起動して Hurl の契約テスト（tests/*.hurl）を L0 → L1 → L2 の順に当てる
  run.py seedtest <dir>  実装を seed.json（第 2 章の出力）で起動し、/healthz が 200 で /api/terms の total が語数と一致することを確かめる
  run.py selftest     Python で書いた検索と関係の導出の規則を seed.test.json に当て、tests/l1_read.hurl の期待値と照合する

終了コード: 0 = 狙うレベルまで通った、1 = 落ちた、2 = 使い方や app.toml の誤り。
"""

import json
import os
import re
import shutil
import signal
import socket
import string
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path
from urllib.parse import unquote

WIKI = Path(__file__).resolve().parent
LEVELS = {"L0": ["l0_health"], "L1": ["l1_read"], "L2": ["l2_write", "l2_errors"]}
DERIVED = {("broader", "out"): "broader", ("broader", "in"): "narrower",
           ("related", "out"): "related", ("related", "in"): "related",
           ("requires", "out"): "requires", ("requires", "in"): "required_by",
           ("alternative", "out"): "alternative", ("alternative", "in"): "alternative",
           ("implements", "out"): "implements", ("implements", "in"): "implemented_by"}


# ---------------------------------------------------------------- test


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def healthz_ok(base):
    try:
        with urllib.request.urlopen(base + "/healthz", timeout=2) as r:
            return r.status == 200
    except OSError:
        return False


def stop(proc):
    """プロセスグループごと SIGTERM し、5 秒待って残っていれば SIGKILL する。"""
    for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 2)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            break
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            proc.poll()  # グループの先頭（シェル）が終わっていれば回収する。ゾンビのままだと killpg(0) が成功し続ける
            try:
                os.killpg(proc.pid, 0)  # グループに生きているプロセスが残っているか
            except ProcessLookupError:
                break
            time.sleep(0.1)
    proc.wait()


def cmd_test(app_dir, seed_only=False):
    """seed_only: seed.json で起動して語数だけを確かめる（Hurl は当てない）。"""
    app_dir = Path(app_dir).resolve()
    try:
        app = tomllib.loads((app_dir / "app.toml").read_text(encoding="utf-8"))
        for key in ("id", "framework", "kind", "start"):
            if not isinstance(app.get(key), str) or not app[key]:
                raise ValueError(f"app.toml に文字列の `{key}` が無い")
        target = app.get("level", "L2")
        if target not in LEVELS:
            raise ValueError(f"level は {', '.join(LEVELS)} のどれか: {target!r}")
    except (OSError, ValueError) as e:  # tomllib.TOMLDecodeError も ValueError
        print(f"app.toml: {e}", file=sys.stderr)
        return 2
    if app["kind"] != "server":
        print(f"kind = {app['kind']!r} は契約テストの対象外（server だけ）", file=sys.stderr)
        return 2
    hurl = shutil.which("hurl")
    if not hurl and not seed_only:
        print("hurl が見つからない（mise install --locked hurl）", file=sys.stderr)
        return 2

    port = free_port()
    base = f"http://127.0.0.1:{port}"
    reached, failed = None, False
    with tempfile.TemporaryDirectory(prefix="wiki-test-") as tmp:
        env = dict(os.environ, PORT=str(port), HOST="127.0.0.1", WIKI_DB=f"{tmp}/wiki.db",
                   WIKI_SEED=str(WIKI / ("seed.json" if seed_only else "seed.test.json")))
        log_path = Path(tmp) / "server.log"
        if app.get("build"):
            print(f"build: {app['build']}")
            if subprocess.run(app["build"], shell=True, cwd=app_dir, env=env).returncode != 0:
                print("build に失敗した", file=sys.stderr)
                return 1
        print(f"start: {app['start']}  ({base})")
        with open(log_path, "wb") as log:
            proc = subprocess.Popen(app["start"], shell=True, cwd=app_dir, env=env, stdout=log, stderr=log,
                                    start_new_session=True)  # 新しいプロセスグループ
        try:
            deadline = time.monotonic() + 60
            while not healthz_ok(base):
                if proc.poll() is not None or time.monotonic() > deadline:
                    why = "起動に失敗した" if proc.poll() is not None else "60 秒以内に /healthz が 200 を返さなかった"
                    print(f"{why}。サーバのログ:\n{log_path.read_text(errors='replace')[-2000:]}", file=sys.stderr)
                    return 1
                time.sleep(0.5)
            if seed_only:
                expected = len(json.loads((WIKI / "seed.json").read_text(encoding="utf-8"))["terms"])
                with urllib.request.urlopen(base + "/api/terms?limit=1", timeout=5) as r:
                    total = json.load(r)["total"]
                print(f"{app['id']}: seed.json {expected} 語で起動、/api/terms の total = {total}")
                return 0 if total == expected else 1
            for level in LEVELS:
                files = [str(WIKI / "tests" / f"{n}.hurl") for n in LEVELS[level]]
                print(f"== {level}: {' '.join(LEVELS[level])}", flush=True)
                r = subprocess.run([hurl, "--test", "--jobs", "1", "--variable", f"base={base}",
                                    "--variable", f"base_alt=http://localhost:{port}",  # 別のクライアントの代わり（Cookie は host ごと）
                                    "--variable", f"framework={app['framework']}", *files])
                if r.returncode != 0:
                    failed = True
                    break
                reached = level
                if level == target:
                    break
        finally:
            stop(proc)
        if failed:
            print(f"サーバのログ（末尾）:\n{log_path.read_text(errors='replace')[-1000:]}", file=sys.stderr)
    print(f"{app['id']}: reached {reached or 'none'} (target {target})")
    return 0 if reached == target else 1


# ---------------------------------------------------------------- selftest


def ascii_lower(s):
    return s.translate(str.maketrans(string.ascii_uppercase, string.ascii_lowercase))


def load_model():
    seed = json.loads((WIKI / "seed.test.json").read_text(encoding="utf-8"))
    terms = {t["slug"]: t for t in seed["terms"]}
    rels = {s: {k: set() for k in DERIVED.values()} for s in terms}
    for r in seed["relations"]:
        rels[r["from"]][DERIVED[(r["type"], "out")]].add(r["to"])
        rels[r["to"]][DERIVED[(r["type"], "in")]].add(r["from"])
    return terms, {s: {k: sorted(v) for k, v in d.items()} for s, d in rels.items()}


def model_search(terms, q):
    """部分一致。ASCII の英字だけ大文字小文字を区別せず、%・_・\\ は文字として扱う。"""
    q = ascii_lower(q)
    fields = ("slug", "ja", "en", "yomi", "definition")
    return sorted(s for s, t in terms.items()
                  if any(q in ascii_lower(t[f]) for f in fields) or any(q in ascii_lower(a) for a in t["aliases"]))


def cmd_selftest():
    terms, rels = load_model()
    text = (WIKI / "tests" / "l1_read.hurl").read_text(encoding="utf-8")
    problems, checked = [], 0
    assert len(terms) == 12, "seed.test.json は 12 語"
    # 要求の行から次の要求の行までを 1 つのまとまりとして読み、期待値の行をモデルと比べる
    for block in re.split(r"(?m)^(?=GET |POST |PUT |DELETE )", text):
        m = re.match(r"GET \{\{base\}\}/api/terms\?q=([^&\s]*)\s", block)
        if m:  # 検索: 件数と slug の並び
            q = unquote(m.group(1))
            expected = model_search(terms, q)
            for total in re.findall(r'jsonpath "\$\.total" == (\d+)', block):
                checked += 1
                if int(total) != len(expected):
                    problems.append(f"q={q!r}: Hurl は {total} 件、モデルは {len(expected)} 件")
            for i, slug in re.findall(r'jsonpath "\$\.items\[(\d+)\]\.slug" == "(.+)"', block):
                checked += 1
                if expected[int(i):int(i) + 1] != [slug]:
                    problems.append(f"q={q!r}: items[{i}] は Hurl が {slug!r}、モデルは {expected[int(i):int(i) + 1]}")
        m = re.match(r"GET \{\{base\}\}/api/terms/([a-z0-9-]+)\s", block)
        if m and m.group(1) in rels:  # 詳細: 関係の導出（件数と slug）
            derived = rels[m.group(1)]
            for kind, n in re.findall(r'jsonpath "\$\.relations\.(\w+)" count == (\d+)', block):
                checked += 1
                if int(n) != len(derived[kind]):
                    problems.append(f"{m.group(1)}.{kind}: Hurl は {n} 件、モデルは {len(derived[kind])} 件")
            for kind, i, slug in re.findall(r'jsonpath "\$\.relations\.(\w+)\[(\d+)\]\.slug" == "(.+)"', block):
                checked += 1
                if derived[kind][int(i):int(i) + 1] != [slug]:
                    problems.append(f"{m.group(1)}.{kind}[{i}]: Hurl は {slug!r}、モデルは {derived[kind][int(i):int(i) + 1]}")
    for p in problems:
        print("selftest: " + p, file=sys.stderr)
    if checked < 50:
        problems.append("照合できた期待値が少なすぎる（l1_read.hurl の書き方を確かめる）")
        print(f"selftest: 照合 {checked} 件", file=sys.stderr)
    if not problems:
        print(f"selftest ok: {checked} 件の期待値がモデルと一致")
    return 1 if problems else 0


def main(argv):
    if len(argv) == 3 and argv[1] == "test":
        return cmd_test(argv[2])
    if len(argv) == 3 and argv[1] == "seedtest":
        return cmd_test(argv[2], seed_only=True)
    if len(argv) == 2 and argv[1] == "selftest":
        return cmd_selftest()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
