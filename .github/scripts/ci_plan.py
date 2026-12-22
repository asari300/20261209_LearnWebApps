"""変わったファイルから、回すべき検査（mise のタスク）を決めて出す。`mise run ci:plan [base]`（base の省略は main）。

手元で作業中に使う。CI（.github/workflows/ci.yml）はこれで絞らず、main への push で全部（mise run check）を回す。
迷ったら全部: RULES にも DOCS にも当たらないファイルが 1 つでもあれば `check` だけを出す。
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALL = ["check"]
MD = "md:lint"
PORTAL = ["portal:check", "glossary:test"]  # glossary:test はポータルの dist/ の JSON-LD も読む
CARDS = ["cards:check", "cards:test"]
STDLIB = "src/Python/wiki-stdlib"
HANDMADE = "src/Python/wiki-handmade"

# (パスの接頭辞, 回すタスク)。先に当たった 1 つを使う。spec/・mise.toml・.github/ などは書かない（= 全部）
RULES = [
    ("doc/research/glossary-candidates.tsv", ["glossary:test"]),
    ("content/glossary/", ["spec:check", *PORTAL, *CARDS]),
    ("content/chapters/", PORTAL),
    ("content/cards/", CARDS),
    ("dist/anki/", CARDS),
    ("src/Astro/portal/", PORTAL),
    (f"{STDLIB}/", ["spec:check", "stdlib:test", f"wiki:test {STDLIB}", f"wiki:seedtest {STDLIB}"]),
    (f"{HANDMADE}/", ["spec:check", "handmade:test", f"wiki:test {HANDMADE}"]),
    ("src/Python/proto-lab-h2h3/", ["h2h3:test"]),
    ("src/Python/anki-cards/", CARDS),
    ("src/Python/glossary-tools/", ["glossary:test"]),
]
DOCS = ("doc/", "log/", ".claude/skills/", "CLAUDE.md", "README.md")  # この下の *.md は md:lint だけ


def plan(paths):
    """変わったパス（リポジトリの根から）の一覧 → タスクの一覧。空の一覧は全部。"""
    tasks = set()
    for path in paths:
        name = path.rsplit("/", 1)[-1]
        if name.endswith(".lock") or name == "pnpm-lock.yaml":
            return ALL
        if path.endswith(".md"):
            tasks.add(MD)
        rule = next((t for prefix, t in RULES if path.startswith(prefix)), None)
        if rule is not None:
            tasks.update(rule)
            if name == "app.toml":  # ポータルが全部の app.toml を読む
                tasks.add("portal:check")
        elif not (path.endswith(".md") and path.startswith(DOCS)):
            return ALL
    return sorted(tasks) or ALL


def changed(base):
    """base との分岐点から作業ツリーまでに変わったパス（未コミットと未追跡を含む。改名は両方の名前）。"""
    def git(*args):
        out = subprocess.run(["git", "-C", str(ROOT), *args, "-z"], check=True, stdout=subprocess.PIPE,
                             encoding="utf-8", errors="surrogateescape").stdout
        return [p for p in out.split("\0") if p]

    return (git("diff", "--name-only", "--no-renames", "--merge-base", base)
            + git("ls-files", "--others", "--exclude-standard"))


def main(argv):
    try:
        paths = changed(argv[1] if len(argv) > 1 else "main")
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"ci_plan: 差分を取れないので全部: {e}", file=sys.stderr)
        paths = []
    for task in plan(paths):
        print(f"mise run {task}")


if __name__ == "__main__":
    main(sys.argv)
