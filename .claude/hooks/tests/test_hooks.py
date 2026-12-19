"""Tests of the Stop decision, the SessionStart context and the guard process (fail closed)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOOKS))

from check_on_stop import changed_paths, code_changed, decide  # noqa: E402
from session_context import branch_warning, build, newest_journal, state_is_stale  # noqa: E402


class StopDecision(unittest.TestCase):
    def test_never_blocks_twice(self):
        self.assertIsNone(decide(True, ["server/app/x.py"], lambda: (False, "red"), True))

    def test_red_checks_block_with_output(self):
        reason = decide(False, ["server/app/x.py"], lambda: (False, "FAILED test_x"), False)
        self.assertIn("FAILED test_x", reason)

    def test_green_checks_and_fresh_state_allow(self):
        self.assertIsNone(decide(False, ["server/app/x.py"], lambda: (True, "ok"), False))

    def test_docs_only_changes_do_not_run_checks(self):
        def boom():
            raise AssertionError("checks must not run for docs-only changes")
        self.assertIsNone(decide(False, ["docs/STATE.md", "plans/001-x/tasks.md"], boom, False))

    def test_stale_state_reminds_checkpoint(self):
        self.assertIn("/checkpoint", decide(False, [], lambda: (True, ""), True))

    def test_changed_paths_parses_porcelain(self):
        porcelain = " M docs/a.md\n?? server/new.py\nR  old.py -> scripts/new.py\n"
        self.assertEqual(changed_paths(porcelain), ["docs/a.md", "server/new.py", "scripts/new.py"])
        self.assertTrue(code_changed(["scripts/check.py"]))
        self.assertFalse(code_changed(["docs/a.md", "mockups/001/index.html"]))


class SessionContext(unittest.TestCase):
    def test_prints_state_and_compaction_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "STATE.md").write_text("# State\n## Next\n1. do x\n", encoding="utf-8")
            text = build(root, "compact")
        self.assertIn("1. do x", text)
        self.assertIn("compacted", text)

    def test_missing_state_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("missing", build(Path(tmp), "startup"))

    def test_branch_warning_follows_adr_0016(self):
        self.assertIsNone(branch_warning("develop"))
        self.assertIsNone(branch_warning(""))
        self.assertIn("git checkout develop", branch_warning("main") or "")
        self.assertIn("plan/006-x", branch_warning("plan/006-x") or "")

    def test_stale_compare(self):
        self.assertTrue(state_is_stale("200", "100"))
        self.assertFalse(state_is_stale("100", "100"))
        self.assertTrue(state_is_stale("100", ""))


class NewestJournal(unittest.TestCase):
    """The newest entry is the one added last, not the one whose name sorts last: a name can carry a wrong time."""

    def repo(self, tmp: str) -> Path:
        root = Path(tmp)
        (root / "docs" / "journal").mkdir(parents=True)
        for args in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"]):
            subprocess.run(["git", "-C", tmp, *args], check=True)
        return root

    def add(self, root: Path, name: str, commit: bool = True) -> None:
        (root / "docs" / "journal" / name).write_text("# x\n", encoding="utf-8")
        if commit:
            subprocess.run(["git", "-C", str(root), "add", f"docs/journal/{name}"], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", name], check=True)

    def test_the_entry_committed_last_wins_over_a_later_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.repo(tmp)
            self.add(root, "2026-12-17-2340-draft.md")
            self.add(root, "2026-12-17-2227-done.md")
            self.assertEqual(newest_journal(root), "docs/journal/2026-12-17-2227-done.md")

    def test_an_uncommitted_entry_is_the_newest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.repo(tmp)
            self.add(root, "2026-12-17-2340-draft.md")
            self.add(root, "2026-12-17-0900-new.md", commit=False)
            self.assertEqual(newest_journal(root), "docs/journal/2026-12-17-0900-new.md")

    def test_without_git_the_name_decides(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "docs" / "journal"
            folder.mkdir(parents=True)
            for name in ("2026-12-16-a.md", "2026-12-17-b.md"):
                (folder / name).write_text("x", encoding="utf-8")
            self.assertEqual(newest_journal(Path(tmp)), "docs/journal/2026-12-17-b.md")


class GuardProcess(unittest.TestCase):
    def run_guard(self, stdin: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(HOOKS / "guard.py")], input=stdin, capture_output=True,
                              text=True, encoding="utf-8")

    def test_deny_is_printed_as_pretooluse_json(self):
        done = self.run_guard(json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"}}))
        out = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "deny"))

    def test_allowed_call_prints_nothing(self):
        done = self.run_guard(json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}}))
        self.assertEqual((done.returncode, done.stdout.strip()), (0, ""))

    def test_bad_input_fails_with_nonzero_exit(self):
        # With onFailure "block" in settings.json, a non-zero exit denies the call (fail closed).
        self.assertNotEqual(self.run_guard("not json").returncode, 0)


if __name__ == "__main__":
    unittest.main()
