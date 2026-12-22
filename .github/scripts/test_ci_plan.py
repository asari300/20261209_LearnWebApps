"""ci_plan.py の試験（`python3 -I .github/scripts/test_ci_plan.py`。`mise run check` に入っている）。"""

import sys
import tomllib
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python -I はスクリプトの場所を path に入れない

from ci_plan import ALL, HANDMADE, MD, ROOT, RULES, STDLIB, plan  # noqa: E402

CHECK = tomllib.loads((ROOT / "mise.toml").read_text(encoding="utf-8"))["tasks"]["check"]
CHECK_TASKS = set(CHECK["depends"]) | {s["task"] for s in CHECK["run"] if isinstance(s, dict)}


class Plan(unittest.TestCase):
    def test_all(self):
        for path in ["spec/wiki/openapi.yaml", "spec/wiki/README.md", "mise.toml", "mise.lock", "uv.lock",
                     "src/Astro/portal/pnpm-lock.yaml", f"{HANDMADE}/uv.lock", ".github/workflows/ci.yml",
                     "src/Rust/wiki-axum/src/main.rs", "src/Rust/wiki-axum/README.md", "doc/plan/x.py"]:
            self.assertEqual(plan([path]), ALL, path)
            self.assertEqual(plan([f"{STDLIB}/app.py", path, "log/work/x.md"]), ALL, path)
        self.assertEqual(plan([]), ALL)

    def test_one_implementation(self):
        self.assertEqual(plan([f"{STDLIB}/app.py"]),
                         ["spec:check", "stdlib:test", f"wiki:seedtest {STDLIB}", f"wiki:test {STDLIB}"])
        self.assertEqual(plan([f"{HANDMADE}/handmade/app.py"]),
                         ["handmade:test", "spec:check", f"wiki:test {HANDMADE}"])
        self.assertIn("portal:check", plan([f"{STDLIB}/app.toml"]))

    def test_documents(self):
        self.assertEqual(plan(["doc/plan/README.md", "log/work/x.md", "CLAUDE.md"]), [MD])
        self.assertEqual(plan(["content/chapters/00-foundation/x.md"]), ["glossary:test", MD, "portal:check"])

    # 絞っても check から欠けないことの確認は、次の 3 つ
    def test_rules_and_check_have_the_same_tasks(self):
        spec_only = {"spec:lint", "wiki:selftest"}  # 入力が spec/ だけ。spec/ は全部になる（test_all）
        self.assertEqual({MD}.union(spec_only, *(tasks for _, tasks in RULES)), CHECK_TASKS)

    def test_shell_lines_of_check_are_covered_by_all(self):
        inputs = {  # check.run の素のコマンドと、その入力。入力が変われば全部になる
            "uv sync --locked": ["pyproject.toml", "uv.lock"],
            "python3 -I .claude/hooks/test_save_session_log.py": [".claude/hooks/save_session_log.py", ".claude/settings.json"],
            "python3 -I .github/scripts/test_ci_plan.py": [".github/scripts/ci_plan.py"],
        }
        self.assertEqual({s for s in CHECK["run"] if isinstance(s, str)}, set(inputs))
        for paths in inputs.values():
            for path in paths:
                self.assertEqual(plan([path]), ALL, path)

    def test_every_server_is_in_check(self):
        for toml in ROOT.glob("src/*/*/app.toml"):
            if tomllib.loads(toml.read_text(encoding="utf-8"))["kind"] == "server":
                self.assertIn(f"wiki:test {toml.parent.relative_to(ROOT).as_posix()}", CHECK_TASKS)


if __name__ == "__main__":
    unittest.main()
