#!/usr/bin/env python3
"""save_session_log.py の試験。

手本（GlobeMode の S218 の試験）の、トークンの種類ごとの redact と leftovers に、次を足した。
  - git の名前（a）、手元だけの追加の語（b）、サブエージェントの会話（c）
  - フックとして呼ばれたときの終了コード（常に 0）と、--check の終了コード（取りこぼしがあれば 1）
試験のデータは作り物。実在の名前・アドレス・パスを書かない。

実行: python3 -I .claude/hooks/test_save_session_log.py
"""

import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent
sys.path.insert(0, str(HOOKS))
import save_session_log as sl  # noqa: E402
from save_session_log import leftovers, redact, save  # noqa: E402

SCRIPT = HOOKS / "save_session_log.py"
SETTINGS = HOOKS.parent / "settings.json"

# 本物ではない並び（種類ごとの接頭辞と長さだけ合わせる）
TOKENS = [f"{p}_{'a1B2' * 9}" for p in ("ghp", "gho", "ghu", "ghs", "ghr")]


class Redact(unittest.TestCase):
    def test_github_tokens_of_every_kind(self):
        for t in TOKENS:
            text = f"token is {t} ok"
            self.assertNotIn(t, redact(text), t)
            self.assertTrue(leftovers(text), t)           # 伏せていない文は --check が拾う
            self.assertFalse(leftovers(redact(text)), t)

    def test_env_style_names_and_bearer(self):
        # 名前の前に `_` が付く形（\b では当たらなかった。#90）
        for text in ("ANDROID_KEYSTORE_PASSWORD=hunter2hunter2", "export GITHUB_TOKEN=abcd1234efgh",
                     'MY_SECRET="abcd1234efgh"', "TAURI_SIGNING_PRIVATE_KEY=abcd1234efgh",
                     "Authorization: Bearer abcd1234efgh"):
            self.assertNotIn("1234", redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)

    def test_json_quoted_key_pem_and_authorization_token(self):
        # S383: キーの直後に引用符が来る JSON、PEM の秘密鍵（END が切れたものも）、Authorization: token
        pem = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEAabcdefghij\nklmnopqrstuvwxyz0123456789\n-----END RSA PRIVATE KEY-----"
        cut = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC\nKgwggSkAgEAAoIBAQC7VJTUt9Us8cKj\n… （残り 9 字は生ログを参照）"
        for text, secret in (('{"password": "hunter2hunter2"}', "hunter2"), ('{"password":"hunter2hunter2"}', "hunter2"),
                             (f"key:\n{pem}\nend", "MIIE"), (f"key:\n{cut}", "MIIE"),
                             ("Authorization: token gho_short", "gho_short"), ('"Authorization": "Basic dXNlcjpwYXNz"', "dXNlcjpwYXNz")):
            self.assertNotIn(secret, redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)
        self.assertIn("end", redact(f"key:\n{pem}\nend"))      # PEM の外は残す
        self.assertIn("残り", redact(f"key:\n{cut}"))

    def test_numeric_value_after_quoted_key_is_kept(self):
        text = "{'time_to_first_token': 25.680112}"        # 数値は秘密ではない（log/sessions にある形）
        self.assertEqual(redact(text), text)
        self.assertFalse(leftovers(text))

    def test_max_tokens_is_kept(self):
        self.assertEqual(redact("max_tokens=12345678"), "max_tokens=12345678")

    def test_more_secret_shapes(self):
        # 監査: 名前の後ろに _KEY が続く形、--password の空白区切り、短い引用符つきの値、接頭辞つきの素のトークン
        for text, secret in (("AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "wJalrXUtnFEMI"),
                             ("SECRET_KEY=django-insecure-abcdefghijklmnop", "django-insecure"),
                             ("curl --password hunter2hunter2 https://x.example", "hunter2"),
                             ("password: 'hunter2'", "hunter2"),
                             ("npm_" + "a1B2" * 9, "a1B2a1B2"),
                             ("glpat-abcdefghij1234567890", "abcdefghij"),
                             ("key AIza" + "SyA-b_c1" * 4 + "xyz", "SyA-b_c1"),
                             ("jwt eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dBjftJeZ4CVPmB92K27uhbUJU1p1r", "eyJzdWIi")):
            self.assertNotIn(secret, redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)

    def test_harmless_lookalikes_are_kept(self):
        for text in ("max_tokens=4096", "token_count: 12345", "docker login --password-stdin", '{"password": null}',
                     "{'time_to_first_token': 25.680112}"):
            self.assertEqual(redact(text), text)
            self.assertFalse(leftovers(text), text)


class Save(unittest.TestCase):
    def test_lone_surrogate_keeps_md_and_raw_copy(self):
        # 単独のサロゲート（JSON としては正しい）で .md の書き込みが落ちて、前の .md が空にならない
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "t.jsonl"
            rec = {"type": "assistant", "timestamp": "2026-01-02T03:04:05Z", "message": {"role": "assistant", "content": [{"type": "text", "text": "cut here \ud83d"}]}}
            src.write_text(json.dumps(rec) + "\n", encoding="utf-8")      # json.dumps は \ud83d のまま書く
            out = d / "out"
            out.mkdir()
            old = out / "2026-01-02-sid.md"
            old.write_text("previous good log", encoding="utf-8")
            md = save({"session_id": "sid", "transcript_path": str(src)}, out)
            self.assertEqual(md, old)
            self.assertIn("cut here", md.read_text(encoding="utf-8"))
            self.assertTrue((out / "raw" / "2026-01-02-sid.jsonl.gz").stat().st_size > 0)
            with gzip.open(out / "raw" / "2026-01-02-sid.jsonl.gz") as f:
                self.assertEqual(f.read(), src.read_bytes())

    def test_failed_raw_copy_keeps_the_previous_gz(self):
        # 生ログの gz も一時ファイル経由。コピーが途中で落ちても前の gz を壊さない
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = write_jsonl(d / "t.jsonl", [rec("user", "hi")])
            out = d / "out"
            (out / "raw").mkdir(parents=True)
            gz = out / "raw" / "2026-01-02-sid.jsonl.gz"
            gz.write_bytes(b"previous good gz")
            with mock.patch.object(sl.shutil, "copyfileobj", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    save({"session_id": "sid", "transcript_path": str(src)}, out)
            self.assertEqual(gz.read_bytes(), b"previous good gz")

    def test_token_across_the_clip_boundary_is_redacted(self):
        # 切り詰め（800 字）の境界にまたがったトークンも、切る前に伏せ字になる
        token = "ghp_" + "a1B2" * 9
        text = "x" * (sl.MAX_RESULT_CHARS - 11) + " " + token + " tail"
        out = sl.clip(text, sl.MAX_RESULT_CHARS)
        self.assertNotIn("ghp_", out)
        self.assertEqual(leftovers(out), [])
        r = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": text}]}}
        self.assertNotIn("ghp_", sl.render_user(r)[0])


# --------------------------------------------------------------------------- 作り物の transcript

GIT_NAME = "Zorblax Quimby"          # 作り物の git の名前
TERM = "Wumpleton"                    # 作り物の追加の語（個人の名前のつもり）
FAKE_HOME = "/home/fakehomeuser"


def rec(kind, text, ts="2026-01-02T03:04:05.000Z", sidechain=False):
    return {"type": kind, "timestamp": ts, "sessionId": "sid", "cwd": f"{FAKE_HOME}/proj",
            "gitBranch": "feature/x", "isSidechain": sidechain,
            "message": {"role": kind, "content": [{"type": "text", "text": text}]}}


def write_jsonl(path: Path, records) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    return path


def make_project(base: Path, sid="sid", agents=None) -> Path:
    """base/<sid>.jsonl と base/<sid>/subagents/agent-<id>.{jsonl,meta.json} を作る。本体の transcript を返す。"""
    main = write_jsonl(base / f"{sid}.jsonl", [rec("user", "hello main"), rec("assistant", "reply main")])
    for aid, meta in (agents or {}).items():
        sub = base / sid / "subagents"
        write_jsonl(sub / f"agent-{aid}.jsonl",
                    [rec("user", f"task for {aid}", sidechain=True), rec("assistant", f"done {aid}", sidechain=True)])
        if meta is not None:
            (sub / f"agent-{aid}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return main


def fake_names():
    """試験の間、ローカルの名前を作り物だけにする（手元の名前や環境に左右されない）。"""
    return mock.patch.object(sl, "_local_names", return_value={"fakehomeuser", GIT_NAME})


class GitName(unittest.TestCase):
    """a. git config user.name の値を、ローカルの名前に足す。"""

    def setUp(self):
        sl._git_user_name.cache_clear()
        self.addCleanup(sl._git_user_name.cache_clear)

    def test_value_is_read_from_git_config(self):
        done = subprocess.CompletedProcess([], 0, stdout=f"{GIT_NAME}\n", stderr="")
        with mock.patch.object(sl.subprocess, "run", return_value=done):
            self.assertEqual(sl._git_user_name(), GIT_NAME)

    def test_empty_failing_or_missing_git_is_skipped_silently(self):
        for result in (subprocess.CompletedProcess([], 0, stdout="\n", stderr=""),
                       subprocess.CompletedProcess([], 1, stdout="", stderr="")):
            sl._git_user_name.cache_clear()
            with mock.patch.object(sl.subprocess, "run", return_value=result):
                self.assertEqual(sl._git_user_name(), "")
        sl._git_user_name.cache_clear()
        with mock.patch.object(sl.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(sl._git_user_name(), "")
        sl._git_user_name.cache_clear()
        with mock.patch.dict(os.environ, {"PATH": ""}):            # 本物の「git が無い」
            self.assertEqual(sl._git_user_name(), "")

    def test_name_is_in_local_names_and_redacted(self):
        with mock.patch.object(sl, "_git_user_name", return_value=GIT_NAME):
            self.assertIn(GIT_NAME, sl._local_names())
            text = f"Author: {GIT_NAME} <ok>"
            self.assertNotIn("Zorblax", redact(text))
            self.assertIn("<user>", redact(text))
            self.assertTrue(leftovers(text))
            self.assertFalse(leftovers(redact(text)))

    def test_empty_name_is_not_a_local_name(self):
        with mock.patch.object(sl, "_git_user_name", return_value=""):
            self.assertNotIn("", sl._local_names())

    def test_generic_names_are_not_local_names(self):
        # GitHub Actions の runner は、ログイン名もホームのディレクトリ名も "runner"。「test runner」に当たらないようにする。
        # 環境変数（CI）には左右されない
        for env in ({"CI": ""}, {"CI": "true"}):
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(sl.Path, "home", return_value=Path("/home/runner")), \
                    mock.patch.object(sl.getpass, "getuser", return_value="root"), \
                    mock.patch.object(sl, "_windows_profiles", return_value=set()), \
                    mock.patch.object(sl, "_git_user_name", return_value=GIT_NAME):
                self.assertEqual(sl._local_names(), {GIT_NAME})
                self.assertEqual(redact("a test runner"), "a test runner")
                self.assertFalse(leftovers("a test runner"))

    def test_home_and_login_names_are_local_names_whatever_ci_says(self):
        for env in ({"CI": ""}, {"CI": "true"}):
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(sl.Path, "home", return_value=Path(FAKE_HOME)), \
                    mock.patch.object(sl.getpass, "getuser", return_value="fakelogin"), \
                    mock.patch.object(sl, "_windows_profiles", return_value=set()), \
                    mock.patch.object(sl, "_git_user_name", return_value=GIT_NAME):
                self.assertEqual(sl._local_names(), {"fakehomeuser", "fakelogin", GIT_NAME})


class ExtraTerms(unittest.TestCase):
    """b. log/local/redact-terms.txt の語を <redacted> にし、--check でも数える。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.proj = Path(self._tmp.name)
        patcher = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.proj)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def terms_file(self, body: str):
        f = self.proj / "log" / "local" / "redact-terms.txt"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")

    def test_term_is_redacted_and_checked(self):
        self.terms_file(f"# 個人の名前\n\n{TERM}\n")
        text = f"owner is {TERM} here"
        self.assertEqual(redact(text), "owner is <redacted> here")
        self.assertTrue(leftovers(text))
        self.assertFalse(leftovers(redact(text)))

    def test_ignored_lines(self):
        # 空行、# で始まる行、3 字未満の語は無視する。行の前後の空白は取る
        self.terms_file(f"\n   \n# {TERM}\n  #Hashed\nab\n  Quimbly  \n")
        self.assertEqual(sl._extra_terms(), {"Quimbly"})
        self.assertEqual(redact(f"ab {TERM} Hashed Quimbly"), f"ab {TERM} Hashed <redacted>")

    def test_case_is_not_distinguished(self):
        self.terms_file(f"{TERM}\n")
        self.assertNotIn("wumpleton", redact(f"{TERM.lower()} {TERM.upper()}").lower())
        self.assertTrue(leftovers(TERM.upper()))

    def test_longer_term_goes_first(self):
        self.terms_file("Wump\nWumpleton\n")
        self.assertEqual(redact(f"x {TERM} y"), "x <redacted> y")

    def test_no_file_does_nothing(self):
        self.assertEqual(sl._extra_terms(), set())
        self.assertEqual(redact(f"owner is {TERM}"), f"owner is {TERM}")
        self.assertFalse(leftovers(f"owner is {TERM}"))

    def test_placeholders_are_not_broken_by_a_term(self):
        self.terms_file("user\nred\nemail\nprivate\n")
        text = "<user> <redacted> <email> <private-ip>"
        self.assertEqual(redact(text), text)
        self.assertFalse(leftovers(text))

    def test_leftovers_do_not_print_the_term(self):
        self.terms_file(f"{TERM}\n")
        for hit in leftovers(f"a {TERM} b"):
            self.assertNotIn("umple", hit)

    def test_location_falls_back_to_the_repository_of_the_script(self):
        with mock.patch.dict(os.environ):
            del os.environ["CLAUDE_PROJECT_DIR"]
            repo = self.proj / "repo"
            (repo / "log" / "local").mkdir(parents=True)
            (repo / "log" / "local" / "redact-terms.txt").write_text(f"{TERM}\n", encoding="utf-8")
            with mock.patch.object(sl, "ROOT", repo):
                self.assertEqual(sl._extra_terms(), {TERM})
            with mock.patch.object(sl, "ROOT", self.proj / "none"):
                self.assertEqual(sl._extra_terms(), set())

    def test_check_returns_1_for_a_remaining_term_and_0_after_redaction(self):
        self.terms_file(f"{TERM}\n")
        md = self.proj / "a.md"
        md.write_text(f"text {TERM}\n", encoding="utf-8")
        with mock.patch("builtins.print"):
            self.assertEqual(sl.check([str(md)]), 1)
            md.write_text(redact(md.read_text(encoding="utf-8")), encoding="utf-8")
            self.assertEqual(sl.check([str(md)]), 0)

    def test_check_command_returns_1_without_leaking_the_term(self):
        self.terms_file(f"{TERM}\n")
        md = self.proj / "a.md"
        md.write_text(f"text {TERM}\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--check", str(md)], capture_output=True, text=True,
                           env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.proj)})
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(TERM, r.stdout + r.stderr)


class Subagents(unittest.TestCase):
    """c. <セッションID>/subagents/agent-<id>.jsonl を、本体と同じ整形・伏せ字で保存する。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name) / "projects" / "slug"
        self.out = Path(self._tmp.name) / "out"
        patcher = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self._tmp.name)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_save(self, main):
        with fake_names():
            return save({"session_id": "sid", "transcript_path": str(main)}, self.out)

    def test_each_agent_gets_a_redacted_md_and_a_raw_copy(self):
        main = make_project(self.base, agents={
            "a1": {"description": "調べる | 作業\n二行目", "model": "sonnet", "effort": "high"},
            "b2": {"description": "second", "model": "opus", "effort": "low"}})
        sub = self.base / "sid" / "subagents" / "agent-a1.jsonl"
        write_jsonl(sub, [rec("user", f"mail fake.person@example.com in {FAKE_HOME}/x by {GIT_NAME}", sidechain=True),
                          rec("assistant", f"token ghp_{'a1B2' * 9}", sidechain=True)])
        md = self.run_save(main)
        self.assertEqual(md.name, "2026-01-02-sid.md")
        a1 = self.out / "2026-01-02-sid-agent-a1.md"
        b2 = self.out / "2026-01-02-sid-agent-b2.md"
        self.assertTrue(a1.exists() and b2.exists())
        text = a1.read_text(encoding="utf-8")
        for expected in ("# サブエージェント記録 a1", "`sid`", "調べる \\| 作業 二行目", "sonnet", "high", "<email>", "~/x", "<user>"):
            self.assertIn(expected, text)
        for secret in ("fake.person", "fakehomeuser", "Zorblax", "ghp_"):
            self.assertNotIn(secret, text)
        self.assertFalse(leftovers(text))
        self.assertIn("opus", b2.read_text(encoding="utf-8"))
        raw = self.out / "raw" / "2026-01-02-sid-agent-a1.jsonl.gz"
        with gzip.open(raw) as f:
            self.assertEqual(f.read(), sub.read_bytes())          # 生ログは伏せ字なしの写し
        self.assertTrue((self.out / "raw" / "2026-01-02-sid-agent-b2.jsonl.gz").exists())
        self.assertEqual(sorted(p.name for p in self.out.glob("*.md")),
                         ["2026-01-02-sid-agent-a1.md", "2026-01-02-sid-agent-b2.md", "2026-01-02-sid.md"])

    def test_missing_or_broken_meta_gives_dashes(self):
        main = make_project(self.base, agents={"nometa": None, "broken": {}})
        (self.base / "sid" / "subagents" / "agent-broken.meta.json").write_text("{not json", encoding="utf-8")
        self.run_save(main)
        for aid in ("nometa", "broken"):
            text = (self.out / f"2026-01-02-sid-agent-{aid}.md").read_text(encoding="utf-8")
            self.assertIn("| 説明 | - |", text)
            self.assertIn("| モデル | - |", text)
            self.assertIn("| effort | - |", text)

    def test_no_subagents_directory_is_fine(self):
        md = self.run_save(make_project(self.base))
        self.assertEqual([p.name for p in self.out.glob("*.md")], [md.name])

    def test_up_to_date_files_are_skipped_and_stale_ones_are_rewritten(self):
        main = make_project(self.base, agents={"a1": {"description": "d", "model": "m", "effort": "e"}})
        sub = self.base / "sid" / "subagents" / "agent-a1.jsonl"
        old = time.time() - 100
        os.utime(sub, (old, old))
        self.run_save(main)
        md = self.out / "2026-01-02-sid-agent-a1.md"
        raw = self.out / "raw" / "2026-01-02-sid-agent-a1.jsonl.gz"
        md.write_text("MARK", encoding="utf-8")                   # 元より新しい: 飛ばされる
        self.run_save(main)
        self.assertEqual(md.read_text(encoding="utf-8"), "MARK")
        new = time.time() + 100                                    # 元の方が新しい: 書き直す
        os.utime(sub, (new, new))
        self.run_save(main)
        self.assertIn("サブエージェント記録", md.read_text(encoding="utf-8"))
        os.utime(sub, (old, old))
        md.write_text("MARK", encoding="utf-8")
        raw.unlink()                                               # 生ログが無ければ書き直す
        self.run_save(main)
        self.assertTrue(raw.exists())
        self.assertIn("サブエージェント記録", md.read_text(encoding="utf-8"))

    def test_newer_terms_file_or_script_rebuilds_up_to_date_files(self):
        main = make_project(self.base, agents={"a1": {"description": "d", "model": "m", "effort": "e"}})
        md = self.out / "2026-01-02-sid-agent-a1.md"
        terms = Path(self._tmp.name) / "log" / "local" / "redact-terms.txt"
        terms.parent.mkdir(parents=True)
        old = time.time() - 100
        os.utime(self.base / "sid" / "subagents" / "agent-a1.jsonl", (old, old))
        terms.write_text("zzzzz\n", encoding="utf-8")
        os.utime(terms, (old, old))
        self.run_save(main)
        md.write_text("MARK", encoding="utf-8")                   # 元・語のファイルより新しい: 飛ばされる
        self.run_save(main)
        self.assertEqual(md.read_text(encoding="utf-8"), "MARK")
        terms.write_text("zzzzz\nwumpleton\n", encoding="utf-8")   # 語を足した: 作り直される
        self.run_save(main)
        self.assertIn("サブエージェント記録", md.read_text(encoding="utf-8"))
        md.write_text("MARK", encoding="utf-8")
        with mock.patch.object(sl, "__file__", str(terms.with_name("script.py"))):   # スクリプトが md より新しい
            Path(sl.__file__).write_text("", encoding="utf-8")
            new = time.time() + 100
            os.utime(sl.__file__, (new, new))
            self.run_save(main)
        self.assertIn("サブエージェント記録", md.read_text(encoding="utf-8"))

    def test_one_broken_agent_does_not_stop_the_others_or_the_main(self):
        main = make_project(self.base, agents={"good": {"description": "ok", "model": "m", "effort": "e"}})
        (self.base / "sid" / "subagents" / "agent-bad.jsonl").mkdir()        # 読めない（ディレクトリ）
        md = self.run_save(main)
        self.assertTrue(md.exists())
        self.assertTrue((self.out / "2026-01-02-sid-agent-good.md").exists())
        self.assertFalse((self.out / "2026-01-02-sid-agent-bad.md").exists())


class HookAndCheck(unittest.TestCase):
    """フックとして呼ばれたら失敗しても終了コード 0。--check は取りこぼしがあれば 1。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.tmp)}

    def run_script(self, *args, stdin="", script=SCRIPT, env=None):
        return subprocess.run([sys.executable, "-I", str(script), *args], input=stdin, capture_output=True,
                              text=True, env=env or self.env)

    def test_hook_saves_and_returns_0(self):
        main = make_project(self.tmp / "p", agents={"a1": {"description": "d", "model": "m", "effort": "e"}})
        out = self.tmp / "out"
        hook = json.dumps({"session_id": "sid", "transcript_path": str(main)})
        r = self.run_script("--out", str(out), stdin=hook)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertEqual(len(list(out.glob("*.md"))), 2)

    def test_hook_returns_0_on_every_failure(self):
        main = make_project(self.tmp / "p")
        blocker = self.tmp / "blocker"
        blocker.write_text("a file, not a directory", encoding="utf-8")
        good = json.dumps({"session_id": "sid", "transcript_path": str(main)})
        for stdin, out in (("", self.tmp / "o1"), ("{not json", self.tmp / "o2"), ("[]", self.tmp / "o3"),
                           (json.dumps({"session_id": "nope"}), self.tmp / "o4"),
                           (json.dumps({"transcript_path": str(self.tmp / "missing.jsonl")}), self.tmp / "o5"),
                           (good, blocker / "sub")):                  # 出力先を作れない
            r = self.run_script("--out", str(out), stdin=stdin)
            self.assertEqual(r.returncode, 0, (stdin, r.stderr))

    def test_check_returns_1_when_something_is_left_and_0_when_clean(self):
        leak = self.tmp / "leak.md"
        leak.write_text(f"token ghp_{'a1B2' * 9}\n", encoding="utf-8")
        clean = self.tmp / "clean.md"
        clean.write_text("nothing here\n", encoding="utf-8")
        self.assertEqual(self.run_script("--check", str(leak)).returncode, 1)
        self.assertEqual(self.run_script("--check", str(clean), str(leak)).returncode, 1)
        r = self.run_script("--check", str(clean))
        self.assertEqual((r.returncode, "0 件" in r.stdout), (0, True))

    def test_check_returns_1_for_a_file_it_cannot_read(self):
        self.assertEqual(self.run_script("--check", str(self.tmp / "missing.md")).returncode, 1)

    def test_manual_run_without_a_transcript_returns_1(self):
        self.assertEqual(self.run_script("--session", "nope", "--out", str(self.tmp / "o")).returncode, 1)

    def test_settings_json_hooks_run_with_a_fake_hook_input(self):
        # .claude/settings.json の hooks のコマンドを、そのまま sh で動かす（スクリプトを作り物のリポジトリに置く）
        hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
        self.assertTrue(hooks["Stop"][0]["hooks"][0]["async"])
        self.assertEqual(hooks["SessionEnd"][0]["hooks"][0]["timeout"], 60)
        repo = self.tmp / "repo"
        (repo / ".claude" / "hooks").mkdir(parents=True)
        shutil.copy(SCRIPT, repo / ".claude" / "hooks" / "save_session_log.py")
        main = make_project(self.tmp / "p", agents={"a1": {"description": "d", "model": "m", "effort": "e"}})
        stdin = json.dumps({"session_id": "sid", "transcript_path": str(main)})
        for event in ("Stop", "SessionEnd"):
            cmd = hooks[event][0]["hooks"][0]["command"]
            r = subprocess.run(["sh", "-c", cmd], input=stdin, capture_output=True, text=True, cwd=self.tmp,
                               env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
            self.assertEqual((r.returncode, r.stdout), (0, ""), event)
            self.assertEqual(len(list((repo / "log" / "local").glob("*.md"))), 2, event)


if __name__ == "__main__":
    unittest.main()
