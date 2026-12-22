"""doc/research/glossary-candidates.tsv の内部の整合（slug の重複、統合先、正規化後の名前の重複）。"""

import csv
import json
import re
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def normalize(name):
    """content/glossary/README.md の重複判定と同じ: NFKC → 小文字 → 空白・ハイフン・中黒を除く → ひらがな。"""
    name = re.sub(r"[\s\-‐・]", "", unicodedata.normalize("NFKC", name).lower())
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in name)


class Candidates(unittest.TestCase):
    def test_consistency(self):
        with open(ROOT / "doc/research/glossary-candidates.tsv", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        categories = {c["id"] for c in json.loads((ROOT / "content/glossary/categories.json").read_text("utf-8"))}
        by_slug = {r["slug"]: r for r in rows}
        self.assertEqual(len(by_slug), len(rows), "slug が重複")
        live = [r for r in rows if not r["canonical"]]
        for r in rows:
            with self.subTest(r["slug"]):
                self.assertRegex(r["slug"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertIn(r["category"], categories)
                self.assertEqual(r["status"] == "merged", bool(r["canonical"]))
                if r["canonical"]:
                    self.assertFalse(by_slug[r["canonical"]]["canonical"], "統合先がさらに統合されている")
                elif r["status"] == "in-glossary":
                    self.assertTrue((ROOT / f"content/glossary/{r['slug']}.md").is_file())
                else:
                    self.assertEqual(r["status"], "candidate")
        for key in ("slug", "ja", "en"):
            names = [normalize(r[key]) for r in live if r[key]]
            self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [], key)


if __name__ == "__main__":
    unittest.main()
