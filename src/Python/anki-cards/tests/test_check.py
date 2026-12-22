"""W200〜W206 の試験（生成エンジンは使わない）。"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from webcards.check import ROOT, check, check_counts

CLOZE = "cards:\n  - {id: W01-Z-001, topics: [tcp], text: '[[TCP]] は接続型。'}\n"
SELECT = ("cards:\n  - {id: W01-S-001, topics: [tcp], question: '[[]]は接続型。',"
          " choices: [TCP, UDP, IP, DNS], answer: 1, explanation: 理由。}\n")


def run(cloze=CLOZE, select=SELECT, ledger="W01-Z-001\nW01-S-001\n", extra=None, record=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        files = {"content/glossary/tcp.md": "", "content/cards/01-a/cloze.yaml": cloze,
                 "content/cards/01-a/select.yaml": select, "content/cards/_verify/ids.txt": ledger,
                 **(extra or {})}
        for name, text in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        cards, findings = check(root, record=record)
        return cards, [f[0] for f in findings], (root / "content/cards/_verify/ids.txt").read_text()


class CheckTest(unittest.TestCase):
    def test_good(self):
        cards, codes, _ = run()
        self.assertEqual((len(cards), codes), (2, []))

    def test_repository_cards(self):
        self.assertEqual([f for f in check(ROOT)[1] if f[1] == "ERROR"], [])

    def test_w200(self):
        for bad in (
            "cards: [{id: W01-Z-001, text: 空欄なし}]",
            "cards: [{id: W01-Z-001, text: '[[a|]]'}]",
            "cards: [{id: W01-Z-001, text: '[[a]] [[b'}]",
            "cards: [{id: W01-Z-001, text: '[[a]]', topic: [tcp]}]",
            'cards: [{id: W01-Z-001, text: "```\\n[[a]]\\n```"}]',
            "cards: [{id: W01-Z-001, text: '[[a]]'}, {id: W01-Z-001, text: '[[b]]'}]",
            "cards: [",
            "card: []",
        ):
            with self.subTest(bad):
                self.assertIn("W200", run(cloze=bad)[1])
        for old, new in (("answer: 1", "answer: 5"), ("answer: 1", "answer: TCP"), ("DNS]", "TCP]"),
                         ("[[]]は", "[[TCP]]は"), ("explanation: 理由。", "explanation: ''")):
            with self.subTest(new):
                self.assertIn("W200", run(select=SELECT.replace(old, new))[1])
        self.assertIn("W200", run(extra={"content/cards/01-a/clozes.yaml": CLOZE})[1])

    def test_w201_w202(self):
        self.assertEqual(run(cloze=CLOZE.replace("[tcp]", "[nope]"))[1], ["W201"])
        self.assertIn("W202", run(cloze=CLOZE.replace("W01-Z", "W02-Z"))[1])
        self.assertIn("W202", run(cloze=CLOZE.replace("W01-Z", "W01-S").replace("001", "002"))[1])

    def test_w203_w204(self):
        for bad in ("$x", "a`b", "**a**", "a[0]"):
            with self.subTest(bad):
                self.assertIn("W203", run(cloze=CLOZE.replace("[[TCP]]", f"[[{bad}]]"))[1])
        self.assertEqual(run(cloze=CLOZE.replace("TCP", "a" * 18))[1], [])
        self.assertEqual(run(cloze=CLOZE.replace("TCP", "a" * 19))[1], ["W204"])
        self.assertEqual(run(select=SELECT.replace("UDP", "あ" * 11))[1], ["W204"])

    def test_w205(self):
        self.assertEqual(run(ledger="W01-Z-001\nW01-S-001\nW01-Z-009\n")[1], ["W205"])
        self.assertEqual(run(ledger="W01-S-001\n")[1], ["W205"])
        _, codes, ledger = run(ledger="# 台帳\nW01-S-001", record=True)
        self.assertEqual((codes, ledger), ([], "# 台帳\nW01-S-001\nW01-Z-001\n"))

    def test_w206_stale_counts(self):
        cards = run()[0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "counts.json"
            self.assertEqual(check_counts(cards, path)[0][0], "W206")  # 無い
            path.write_text('{"01-a": {"cloze": 1, "select": 1}}')
            self.assertEqual(check_counts(cards, path), [])
            self.assertEqual(check_counts(cards[:1], path)[0][0], "W206")  # 原稿と違う

    def test_build_without_engine_stops_with_one_line(self):
        r = subprocess.run([sys.executable, "-I", "-m", "webcards.cli", "build"],
                           env={**os.environ, "LWA_EXAM_DIR": ""}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertIn("LWA_EXAM_DIR", r.stderr)


if __name__ == "__main__":
    unittest.main()
