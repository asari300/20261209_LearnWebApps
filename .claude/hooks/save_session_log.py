#!/usr/bin/env python3
"""Claude Code のセッション記録を `log/local/` に保存する。

`.claude/settings.json` の Stop / SessionEnd フックから呼ばれる。
標準入力にフックの JSON が来るので、そこから transcript のパスを取り出す。

出力は 2 種類（どちらも git 管理外の log/local/ に置く）。
  log/local/<日付>-<セッションID>.md          読むための整形版。**伏せ字済み**
  log/local/raw/<日付>-<セッションID>.jsonl.gz 完全な生ログ（圧縮）。伏せ字なし
サブエージェントの会話（<セッションID>/subagents/agent-<id>.jsonl）も、同じ整形と伏せ字で
  log/local/<日付>-<セッションID>-agent-<id>.md
  log/local/raw/<日付>-<セッションID>-agent-<id>.jsonl.gz
に書く（すでに書いてあって元より新しいものは飛ばす）。

公開リポジトリにコミットするのは整形版だけ。finish-session スキルが
log/local/ から worktree の log/sessions/ にコピーし、`--check` で取りこぼしを検査してからコミットする。
生ログにはメールアドレスやローカルパスがそのまま入っているので、絶対にコミットしない。

伏せ字にするもの: トークン、メールアドレス、ホームのパス、LAN のアドレス、
ローカルの名前（ホームディレクトリ名・ログイン名・Windows のプロファイル名・`git config user.name`）、
手元だけの追加の語（`log/local/redact-terms.txt`。1 行に 1 語。空行と `#` 始まりの行と 3 字未満の語は無視）。

元は兄弟リポジトリ 20261018_GlobeMode の同名スクリプト。違いは次のとおり。
  - git の名前を伏せ字にする
  - 追加の語のファイル（redact-terms.txt）を読む。置き場は CLAUDE_PROJECT_DIR（あれば）か、このリポジトリの log/local/
  - サブエージェントの会話も保存する
  - "runner" はローカルの名前として扱わない
    （GitHub Actions の runner はログイン名もホームのディレクトリ名も "runner" で、「test runner」のような普通の語に当たるため）
  - サブエージェントの整形版は、元の会話・redact-terms.txt・このスクリプトのどれよりも新しいときだけ飛ばす
    （追加の語や規則を直したあとは、伏せ字をかけ直す）
  - 取りこぼしの表示で、ローカルの名前と追加の語は中身を出さない（CI のログに残さないため）

フックとして呼ばれたときは、失敗しても黙って終了する（終了コードは常に0）。
ログ取りが本作業を止めてはいけない。`--check` だけは、取りこぼしがあれば 1 を返す。
"""

from __future__ import annotations

import argparse
import functools
import getpass
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # .claude/hooks/x.py -> リポジトリ（または worktree）のルート
DEFAULT_OUT = ROOT / "log" / "local"

# 本文をそのまま載せると巨大になるツール結果の上限
MAX_RESULT_CHARS = 800
MAX_TOOL_INPUT_CHARS = 600


# --------------------------------------------------------------------------- 伏せ字

def _local_names() -> set[str]:
    """伏せ字にするローカルの名前。ホームディレクトリ名・ログイン名・Windows のプロファイル名・git の名前。

    "root"・"user"・"runner" は含めない。普通の語に当たって誤検出になるため
    （GitHub Actions の runner は、ログイン名もホームのディレクトリ名も "runner"）。
    """
    names = {Path.home().name}
    try:
        names.add(getpass.getuser())
    except Exception:                            # noqa: BLE001
        pass
    names |= _windows_profiles()
    names.add(_git_user_name())
    return {n for n in names if n and len(n) >= 3 and n not in {"root", "user", "runner"}}


@functools.cache
def _git_user_name() -> str:
    """`git config user.name` の値。git が無い・値が空・失敗のときは空文字（黙って飛ばす）。"""
    try:
        r = subprocess.run(["git", "config", "user.name"], cwd=ROOT, capture_output=True,
                           text=True, errors="replace", timeout=5, check=False)
    except Exception:                            # noqa: BLE001
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _terms_path() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or ROOT) / "log" / "local" / "redact-terms.txt"


def _extra_terms() -> set[str]:
    """手元だけの追加の語。`log/local/redact-terms.txt`（CLAUDE_PROJECT_DIR があればそちら）から読む。

    1 行に 1 語。空行と `#` で始まる行、3 字未満の語は無視する。ファイルが無ければ空。
    機械からは求められない個人の名前（ツール結果に出たもの）を消すのに使う。
    """
    try:
        lines = _terms_path().read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return set()
    terms = {ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")}
    return {t for t in terms if len(t) >= 3}


def _windows_profiles() -> set[str]:
    """WSL から見える Windows のユーザープロファイル名（/mnt/c/Users/<名前>）。

    S006 で Windows 側の LM Studio を調べたとき、パスの外（「プロファイル名 X は読めない」などの文）にも
    プロファイル名が出た。パスの規則だけでは消えないので、名前そのものを伏せ字にする。
    """
    builtin = {"public", "default", "default user", "all users", "defaultuser0", "wsiaccount"}
    try:
        profiles = {d.name for d in Path("/mnt/c/Users").iterdir() if d.is_dir() and d.name.lower() not in builtin}
    except OSError:
        return set()
    # 「姓 名」のような名前は、語に分かれて現れることもある（コマンドの引数など）。4 文字以上の語も消す。
    parts = {w for n in profiles for w in re.split(r"[\s._-]+", n) if len(w) >= 4}
    return profiles | parts


# 順番に意味がある。具体的なもの（トークン・パス）から先に潰す。
REDACTIONS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"), "<redacted>"),   # ghp_ gho_ ghu_ ghs_ ghr_
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "<redacted>"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"), "<redacted>"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<redacted>"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"), "<redacted>"),
    (re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"), "<redacted>"),
    (re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}"), "<redacted>"),
    (re.compile(r"\bAIza[A-Za-z0-9_\-]{35}"), "<redacted>"),      # Google API キー
    (re.compile(r"\beyJ[\w\-]{5,}\.eyJ[\w\-]{5,}\.[\w\-]+"), "<redacted>"),   # JWT
    # PEM の秘密鍵。END が無い（clip で切れた）ときは、続く base64 だけの行までを消す。
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----|(?:\r?\n[A-Za-z0-9+/=]{16,})*)"),
     "<redacted>"),
    # キーの直後に引用符が来る形（JSON の {"password": "..."}）は、値も引用符で始まるものだけ（'time_to_first_token': 2.04 を拾わない）
    # secret_key / secret_access_key（AWS）も。値は 8 字以上、引用符で始まるものは 3 字以上（password: 'abc'）
    (re.compile(r"(?i)(api[_-]?key|private[_-]?key|secret[_-]?(?:access[_-]?)?key|secret|token|password|passwd)\b(['\"][ \t]*:[ \t]*['\"]|[ \t]*[:=](?!:)[ \t]*['\"]?)((?<=['\"])[^\s'\"]{3,}|[^\s'\"]{8,})"),
     r"\1\2<redacted>"),
    (re.compile(r"(?i)(--(?:password|passwd)[ \t]+)(?!-)[^\s'\"]{4,}"), r"\1<redacted>"),
    (re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=\-]{8,}"), r"\1<redacted>"),
    (re.compile(r"(?i)(Authorization['\"]?[ \t]*:[ \t]*['\"]?(?:token|basic)[ \t]+)[^\s'\"]{8,}"), r"\1<redacted>"),
    (re.compile(r"[A-Za-z0-9._%+\-*]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), "<email>"),
    (re.compile(r"/mnt/[a-z]/Users/[^/\s\"'`]+", re.I), "~"),
    (re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'`]+", re.I), "~"),
    (re.compile(r"/home/[^/\s\"'`]+"), "~"),
    # LAN と Tailscale（100.64.0.0/10）のアドレス。10.x は WSL の DNS（10.255.255.254）など説明に使うので残す。
    (re.compile(r"\b(?:192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"), "<private-ip>"),
    (re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b"), "<private-ip>"),
    (re.compile(r"/Users/[^/\s\"'`]+"), "~"),
]


# 伏せ字の置き換え後の印。語の置き換えと検査は、この印の中身を見ない（語が "user" や "red" でも印を壊さない）。
_PLACEHOLDER = r"<(?:redacted|email|user|private-ip)>"


def _word_pattern(words: set[str], flags: int = 0) -> re.Pattern[str] | None:
    """語のどれかに当たる正規表現。group(1) は置き換え済みの印、group(2) が語。長い語を先に試す。"""
    if not words:
        return None
    alt = "|".join(re.escape(w) for w in sorted(words, key=lambda w: (-len(w), w)))
    return re.compile(f"({_PLACEHOLDER})|({alt})", flags)


def redact(text: str) -> str:
    for pat, rep in REDACTIONS:
        text = pat.sub(rep, text)
    # slug（-home-<user>-...）や tmp パスに残る名前。大文字小文字は区別する
    names = _word_pattern(_local_names())
    if names:
        text = names.sub(lambda m: m.group(1) or "<user>", text)
    # 手元だけの追加の語。個人の名前は大文字小文字が揺れるので、区別しない
    terms = _word_pattern(_extra_terms(), re.IGNORECASE)
    if terms:
        text = terms.sub(lambda m: m.group(1) or "<redacted>", text)
    return text


def leftovers(text: str) -> list[str]:
    """伏せ字の取りこぼし。--check で使う。

    ローカルの名前と追加の語は、中身を返さずラベルにする（--check の表示が CI のログなどに残るため）。
    """
    found = []
    for pat, _ in REDACTIONS:
        found += [m.group(0) for m in pat.finditer(text) if "<redacted>" not in m.group(0)]
    for label, pat in (("<ローカルの名前>", _word_pattern(_local_names())),
                       ("<追加の語>", _word_pattern(_extra_terms(), re.IGNORECASE))):
        if pat:
            found += [label for m in pat.finditer(text) if m.group(2)]
    return found


# --------------------------------------------------------------------------- 入力

def project_slug(path: Path) -> str:
    """Claude Code のプロジェクトディレクトリ名。英数字以外を "-" に潰したもの。"""
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def find_transcript(hook: dict) -> Path | None:
    """フックの JSON（または手動実行の引数）から transcript の実体を突き止める。

    `transcript_path` が来ないフックイベントもあるので、その場合は
    session_id をファイル名に持つ jsonl を探す。worktree から手動で実行したときは
    ROOT が worktree になるので、CLAUDE_PROJECT_DIR（メインのチェックアウト）を優先する。
    """
    p = hook.get("transcript_path")
    if p and Path(p).exists():
        return Path(p)

    sid = hook.get("session_id")
    if not sid:
        return None
    projects = Path.home() / ".claude" / "projects"
    bases = [Path(os.environ["CLAUDE_PROJECT_DIR"])] if os.environ.get("CLAUDE_PROJECT_DIR") else []
    bases.append(ROOT)
    for base in bases:
        cand = projects / project_slug(base) / f"{sid}.jsonl"
        if cand.exists():
            return cand
    hits = sorted(projects.glob(f"*/{sid}.jsonl"))
    return hits[0] if hits else None


def latest_transcript(match: str | None = None) -> Path | None:
    """このプロジェクトで最後に更新された transcript（finish-session が今のセッションを指すのに使う）。

    同じプロジェクトで別のセッションが並行して動いていることがあるので、
    match（例: ブランチ名 feature/sNNN-<topic>）を渡すと、それを含む transcript に絞る。
    """
    base = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ROOT)
    files = sorted((Path.home() / ".claude" / "projects" / project_slug(base)).glob("*.jsonl"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for f in files:
        if match is None or match in f.read_text(encoding="utf-8", errors="replace"):
            return f
    return None


def read_records(path: Path) -> list[dict]:
    out = []
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue                      # 書き込み途中の行は捨てる
    return out


# --------------------------------------------------------------------------- 整形

def blocks(message: dict) -> list:
    content = message.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def clip(s: str, n: int) -> str:
    s = s.rstrip()
    return s if len(s) <= n else s[:n] + f"\n… （残り {len(s) - n:,} 字は生ログを参照）"


def render_user(rec: dict) -> list[str]:
    lines = []
    for b in blocks(rec.get("message") or {}):
        if b.get("type") == "text":
            lines.append(b["text"].strip())
        elif b.get("type") == "tool_result":
            body = b.get("content")
            if isinstance(body, list):
                body = "".join(x.get("text", "") for x in body if isinstance(x, dict))
            lines.append("<details><summary>ツール結果</summary>\n\n```\n"
                         + clip(str(body or ""), MAX_RESULT_CHARS) + "\n```\n\n</details>")
    return [x for x in lines if x]


def render_assistant(rec: dict) -> list[str]:
    lines = []
    for b in blocks(rec.get("message") or {}):
        kind = b.get("type")
        if kind == "text":
            lines.append(b["text"].strip())
        elif kind == "thinking":
            lines.append("<details><summary>思考</summary>\n\n"
                         + clip(b.get("thinking", ""), MAX_RESULT_CHARS) + "\n\n</details>")
        elif kind == "tool_use":
            arg = b.get("input") or {}
            label = (arg.get("description") or arg.get("command")
                     or arg.get("file_path") or arg.get("pattern") or "")
            head = f"**🔧 {b.get('name', '?')}**" + (f" — {str(label).splitlines()[0]}"
                                                    if label else "")
            lines.append(head + "\n\n<details><summary>入力</summary>\n\n```json\n"
                         + clip(json.dumps(arg, ensure_ascii=False, indent=1),
                                MAX_TOOL_INPUT_CHARS) + "\n```\n\n</details>")
    return [x for x in lines if x]


def stamp(rec: dict) -> str:
    ts = rec.get("timestamp") or ""
    return ts.replace("T", " ")[:19] if ts else ""


def cell(value: object) -> str:
    """表の 1 マスに入れる文字列。改行を空白にし、`|` を逃がし、長すぎるものは切る。"""
    text = re.sub(r"\s+", " ", str(value if value not in (None, "") else "-")).strip()
    return (text[:200] + "…" if len(text) > 200 else text).replace("|", "\\|")


def render(records: list[dict], session_id: str, agent: dict | None = None) -> str:
    """整形版の本文（伏せ字済み）。agent を渡すとサブエージェントの会話として整形する。

    agent は {"id": ..., "description": ..., "model": ..., "effort": ...}（meta.json の値。無ければ空）。
    """
    meta = next((r for r in records if r.get("cwd")), {})
    times = [r["timestamp"] for r in records if r.get("timestamp")]

    if agent is None:
        title = [f"# セッション記録 {session_id}", "", "| | |", "| --- | --- |"]
    else:
        title = [f"# サブエージェント記録 {agent['id']}", "", "| | |", "| --- | --- |",
                 f"| 親セッション | `{session_id}` |",
                 f"| 説明 | {cell(agent.get('description'))} |",
                 f"| モデル | {cell(agent.get('model'))} |",
                 f"| effort | {cell(agent.get('effort'))} |"]
    out = [*title,
           f"| 開始 | {times[0].replace('T', ' ')[:19] if times else '-'} |",
           f"| 最終更新 | {times[-1].replace('T', ' ')[:19] if times else '-'} |",
           f"| ブランチ | `{meta.get('gitBranch', '-')}` |",
           f"| 作業ディレクトリ | `{meta.get('cwd', '-')}` |",
           f"| やり取り | {sum(1 for r in records if r.get('type') in ('user', 'assistant'))} 件 |",
           "",
           "> 読むための整形版。ツール結果と思考は先頭だけを抜いてある。",
           "> メールアドレス・ローカルの名前とパス・トークンらしき文字列・手元の追加の語は伏せ字にしてある。",
           "> 完全な生ログは作業者の手元の `log/local/raw/` にだけある（コミットしない）。", ""]

    for rec in records:
        kind = rec.get("type")
        if kind == "user":
            body = render_user(rec)
            head = "## 👤 ユーザー"
        elif kind == "assistant":
            body = render_assistant(rec)
            head = "## 🤖 Claude"
        else:
            continue
        if not body:
            continue
        when = stamp(rec)
        out.append(f"{head}{f'　`{when}`' if when else ''}")
        out.append("")
        out += ["\n".join(body), ""]

    return redact("\n".join(out) + "\n")


# --------------------------------------------------------------------------- 実行

def write_log(src: Path, out_dir: Path, name: str, records: list[dict], session_id: str,
              agent: dict | None = None) -> Path:
    """生ログ（gz）と整形版を out_dir に書く。整形版のパスを返す。"""
    raw = out_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    # 生ログを先に写す。整形版は一時ファイル経由で置き換え、書き損じても前の版を空にしない
    with src.open("rb") as f_in, gzip.open(raw / f"{name}.jsonl.gz", "wb", 6) as f_out:
        shutil.copyfileobj(f_in, f_out)
    md = out_dir / f"{name}.md"
    tmp = md.with_name(md.name + ".tmp")
    tmp.write_text(render(records, session_id, agent), encoding="utf-8", errors="replace")   # 単独のサロゲートでも落とさない
    os.replace(tmp, md)
    return md


def read_meta(path: Path) -> dict:
    """agent-<id>.meta.json。無い・壊れているときは空（見出しは "-" になる）。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_subagents(src: Path, session_id: str, name: str, out_dir: Path) -> list[Path]:
    """<transcript の stem>/subagents/agent-<id>.jsonl を、本体と同じ整形・伏せ字で保存する。

    すでに整形版と生ログがあり、整形版が元の会話・redact-terms.txt（あれば）・このスクリプトのどれよりも
    新しいものは飛ばす（フックを遅くしないため）。追加の語や規則を直したあとは、かけ直す。
    1 つが失敗しても、残りは続ける。書いた整形版のパスを返す。
    """
    written = []
    rules = [p.stat().st_mtime for p in (_terms_path(), Path(__file__)) if p.exists()]   # 伏せ字の規則の更新時刻
    for sub in sorted((src.parent / src.stem / "subagents").glob("agent-*.jsonl")):
        try:
            agent_id = sub.stem[len("agent-"):]
            sub_name = f"{name}-agent-{agent_id}"
            md = out_dir / f"{sub_name}.md"
            if (md.exists() and (out_dir / "raw" / f"{sub_name}.jsonl.gz").exists()
                    and md.stat().st_mtime >= sub.stat().st_mtime
                    and all(md.stat().st_mtime > t for t in rules)):
                continue
            agent = {**read_meta(sub.with_name(f"agent-{agent_id}.meta.json")), "id": agent_id}
            written.append(write_log(sub, out_dir, sub_name, read_records(sub), session_id, agent))
        except Exception:                           # noqa: BLE001 — 1 つの失敗で本体や他の分を止めない
            continue
    return written


def save(hook: dict, out_dir: Path) -> Path | None:
    src = find_transcript(hook)
    if src is None:
        return None

    session_id = hook.get("session_id") or src.stem
    records = read_records(src)
    day = (next((r["timestamp"] for r in records if r.get("timestamp")),
                datetime.now().isoformat()))[:10]
    name = f"{day}-{session_id}"

    md = write_log(src, out_dir, name, records, session_id)
    save_subagents(src, session_id, name, out_dir)      # 本体を先に書いてから
    return md


def check(paths: list[str]) -> int:
    bad = 0
    for p in paths:
        hits = leftovers(Path(p).read_text(encoding="utf-8"))
        if hits:
            bad += 1
            print(f"{p}: 伏せ字の取りこぼし {len(hits)} 件 例: {sorted(set(hits))[:5]}")
    print(f"検査 {len(paths)} 件 / 取りこぼしのあるファイル {bad} 件")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session", help="セッションID（手動実行用。標準入力を読まない）")
    ap.add_argument("--transcript", help="transcript の jsonl のパス（手動実行用）")
    ap.add_argument("--latest", action="store_true",
                    help="このプロジェクトで最後に更新された transcript を使う（手動実行用）")
    ap.add_argument("--match", help="--latest の候補を、この文字列を含む transcript に絞る（例: ブランチ名）")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="出力先（既定は log/local）")
    ap.add_argument("--check", nargs="+", metavar="MD", help="伏せ字の取りこぼしを検査する")
    args = ap.parse_args(argv)

    if args.check:
        return check(args.check)

    manual = bool(args.session or args.transcript or args.latest)
    if args.latest:
        t = latest_transcript(args.match)
        hook = {"session_id": t.stem if t else None, "transcript_path": str(t) if t else None}
    elif manual:
        hook = {"session_id": args.session, "transcript_path": args.transcript}
    else:
        try:
            hook = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            hook = {}

    md = save(hook, Path(args.out))
    if manual:
        if md is None:
            print("transcript が見つからない", file=sys.stderr)
            return 1
        print(md)
    return 0


if __name__ == "__main__":
    is_check = "--check" in sys.argv[1:]
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:                            # noqa: BLE001 — ログ取りで作業を止めない
        sys.exit(1 if is_check else 0)
