"""A hook that is there and that nobody runs is found: in settings.json, and in git."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from checks import harness_checks as hc


class HooksAreWiredTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for path in (".claude/hooks/guard.py", ".claude/hooks/check_on_stop.py", ".githooks/pre-push"):
            self.write(path, "x")

    def write(self, path: str, text: str) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def settings(self, *hooks: tuple[str, str]) -> list[str]:
        found = {event: [{"hooks": [{"command": "python", "args": [f"${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{name}"], "onFailure": "block"}]}]
                 for event, name in hooks}
        self.write(".claude/settings.json", json.dumps({"hooks": found}))
        return hc.check_settings(self.root)

    def test_a_hook_file_that_its_event_does_not_run_is_named(self) -> None:
        self.assertEqual(self.settings(("PreToolUse", "guard.py"), ("Stop", "check_on_stop.py")), [])
        self.assertEqual(len(self.settings()), 2)
        self.assertIn("PreToolUse: does not run .claude/hooks/guard.py", self.settings(("Stop", "guard.py"), ("PreToolUse", "check_on_stop.py"))[0])

    def test_git_must_run_the_pre_push_hook(self) -> None:
        def git(*args: str) -> None:
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

        with mock.patch.dict(os.environ):
            os.environ.pop("CI", None)
            self.assertEqual(hc.check_git_hook(self.root), [])  # no repository
            git("init", "-q")
            git("config", "core.hooksPath", ".husky")
            self.assertEqual(len(hc.check_git_hook(self.root)), 1)
            self.write(".husky/pre-push", "npm test\n")
            self.assertEqual(len(hc.check_git_hook(self.root)), 1)
            self.write(".husky/pre-push", "npm test\nsh .githooks/pre-push\n")
            self.assertEqual(hc.check_git_hook(self.root), [])
            git("config", "core.hooksPath", ".githooks")
            self.assertEqual(hc.check_git_hook(self.root), [])
            git("config", "--unset", "core.hooksPath")
            self.assertEqual(len(hc.check_git_hook(self.root)), 1)
            os.environ["CI"] = "true"
            self.assertEqual(hc.check_git_hook(self.root), [])


if __name__ == "__main__":
    unittest.main()
