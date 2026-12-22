"""webcards check | build | pack | resolve"""

import argparse
import sys

from . import build as engine_side
from .check import ROOT, check, check_counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="webcards", description="content/cards/ の検査と Anki の生成")
    ap.add_argument("command", choices=["check", "build", "pack", "resolve"])
    ap.add_argument("--record", action="store_true", help="check: 新しい ID を台帳に足す")
    args = ap.parse_args(argv)

    cards, findings = check(record=args.record)
    if args.command == "check":
        findings += check_counts(cards, ROOT / "dist/anki/counts.json")
    errors = [f for f in findings if f[1] == "ERROR"]
    if args.command == "check" or errors:
        for code, severity, where, message in findings:
            print(f"{severity} {code} {where}: {message}")
        print(f"原稿の検査: {len(cards)} 枚、ERROR {len(errors)} 件、WARN {len(findings) - len(errors)} 件")
        return 1 if errors else 0

    out = ROOT / "dist/anki"
    try:
        if args.command == "build":
            return engine_side.build(ROOT, cards, findings, out)
        if args.command == "pack":
            path = engine_side.pack(cards, ROOT / ".cache/anki/resolve/pack.md")
            print(path.relative_to(ROOT))
            return 0
        return engine_side.resolve(cards, ROOT / "content/cards/_verify", out / "reports/resolve_report.md")
    except engine_side.EngineMissing as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
