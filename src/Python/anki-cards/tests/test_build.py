"""生成と突合の試験。手元の生成エンジン（LWA_EXAM_DIR）があるときだけ走る。"""

import contextlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from webcards import build
from webcards.check import ROOT, check

HOME = os.environ.get("LWA_EXAM_DIR", "")


@unittest.skipUnless(HOME and (Path(HOME) / "src").is_dir(), "LWA_EXAM_DIR（生成エンジン）が無い")
class BuildTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_build(self):
        import genanki

        cards, findings = check(ROOT)
        self.assertEqual(build.build(ROOT, cards, findings, self.out), 0)
        rows = [line.split("\t") for name in ("lwa_cloze.tsv", "lwa_mcq.tsv")
                for line in (self.out / name).read_text(encoding="utf-8").splitlines() if not line.startswith("#")]
        self.assertEqual(sorted(r[1] for r in rows), sorted(c["id"] for c in cards))
        with zipfile.ZipFile(self.out / "LearnWebApps.apkg") as z:
            z.extract("collection.anki2", self.out)
        with contextlib.closing(sqlite3.connect(self.out / "collection.anki2")) as db:
            notes = db.execute("select guid, flds from notes").fetchall()
        self.assertEqual(len(notes), len(rows))
        for guid, fields in notes:
            self.assertEqual(guid, genanki.guid_for("learnwebapps", fields.split("\x1f")[0]))
        counts = json.loads((self.out / "counts.json").read_text())
        self.assertEqual(sum(v["cloze"] + v["select"] for v in counts.values()), len(cards))

    def test_notation(self):
        html = build.load_engine().anki.to_anki_html
        self.assertEqual(html(r"\$HOME と `\$x`"), '$HOME と <span class="code">$x</span>')
        front = html(build.load_engine().cloze.front("`[[secretword]]`"))
        self.assertTrue(front.startswith('<span class="code">\\('), front)
        self.assertNotIn("secretword", front)

    def test_pack_and_resolve(self):
        cards = [{"id": "W01-Z-001", "kind": "cloze", "text": "[[secretword|altword]] を使う。"},
                 {"id": "W01-S-001", "kind": "mcq", "question": "[[]]は?", "choices": list("abcd"), "answer": 2}]
        text = build.pack(cards, self.out / "pack.md").read_text(encoding="utf-8")
        self.assertNotIn("secretword", text)
        self.assertNotIn("altword", text)
        verify, report = self.out / "_verify", self.out / "report.md"
        verify.mkdir()
        self.assertEqual(build.resolve(cards, verify, report), 1)  # 未解答
        (verify / "a.yaml").write_text("answers: {W01-Z-001: [altword], W01-S-001: 3}\n")
        self.assertEqual(build.resolve(cards, verify, report), 1)  # 不一致
        (verify / "b.yaml").write_text("rulings: {W01-S-001: 解き手の誤り}\n", encoding="utf-8")
        self.assertEqual(build.resolve(cards, verify, report), 0)


if __name__ == "__main__":
    unittest.main()
