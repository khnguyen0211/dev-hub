"""Tests of scripts/deploy_changes.py (ADR 0018): which pushes to main redeploy production."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

import deploy_changes as dc


def fake_git(ancestor: bool = True, diff: str = "", diff_fails: bool = False):  # type: ignore[no-untyped-def]
    def git(*args: str) -> subprocess.CompletedProcess[str]:
        if args[0] == "merge-base":
            return subprocess.CompletedProcess(args, 0 if ancestor else 1, "", "")
        if args[0] == "diff":
            return subprocess.CompletedProcess(args, 1 if diff_fails else 0, diff, "")
        raise AssertionError(args)

    return git


class RuntimePaths(unittest.TestCase):
    def test_runtime_files_count(self) -> None:
        paths = ["server/app/main.py", "web/src/App.tsx", "deploy/Caddyfile", "compose.yaml",
                 "scripts/prod/update.sh", "server/migrations/versions/0006_x.py", ".env.example"]
        self.assertEqual(dc.runtime_paths(paths), paths)

    def test_non_runtime_files_do_not(self) -> None:
        paths = ["docs/STATE.md", "plans/006-continuous-deploy/tasks.md", "mockups/005/round-1/index.html",
                 "evals/s1.md", "clients/claude-code-plugin/cli.py", "contracts/openapi.json", ".claude/hooks/guard.py",
                 ".github/workflows/check.yml", "scripts/check.py", "scripts/checks/code_checks.py",
                 "scripts/smoke_prod.py", "scripts/prod/tests/deploy_sandbox_test.sh", "server/CLAUDE.md", "web/CLAUDE.md", "README.md", "CLAUDE.md", "cspell.json"]
        self.assertEqual(dc.runtime_paths(paths), [])

    def test_prefix_lookalikes_still_count(self) -> None:
        # A folder that only starts like a non-runtime one, and Markdown inside the server, are runtime.
        paths = ["server/docs/x.py", "scripts/prod/new.sh", "docsite/a", "server/app/notes.md"]
        self.assertEqual(dc.runtime_paths(paths), paths)


class Decide(unittest.TestCase):
    def test_docs_only_push_skips(self) -> None:
        verdict, reason = dc.decide("888d009", "a" * 40, fake_git(diff="docs/STATE.md\nplans/x/tasks.md\n"))
        self.assertEqual(verdict, "skip")
        self.assertIn("888d009", reason)

    def test_server_change_deploys_and_names_it(self) -> None:
        verdict, reason = dc.decide("888d009", "a" * 40, fake_git(diff="docs/a.md\nserver/app/main.py\n"))
        self.assertEqual(verdict, "deploy")
        self.assertIn("server/app/main.py", reason)

    def test_unknown_running_commit_deploys(self) -> None:
        for running in ("", "none", "xyz1234", "12ab"):
            self.assertEqual(dc.decide(running, "a" * 40, fake_git())[0], "deploy", running)

    def test_running_commit_not_an_ancestor_deploys(self) -> None:
        self.assertEqual(dc.decide("888d009", "a" * 40, fake_git(ancestor=False))[0], "deploy")

    def test_git_diff_failure_deploys(self) -> None:
        self.assertEqual(dc.decide("888d009", "a" * 40, fake_git(diff_fails=True))[0], "deploy")

    def test_no_change_at_all_skips(self) -> None:
        self.assertEqual(dc.decide("888d009", "a" * 40, fake_git(diff=""))[0], "skip")

    def test_cli_needs_two_arguments(self) -> None:
        self.assertEqual(dc.main(["888d009"]), 2)


class RealGit(unittest.TestCase):
    """Against a real repository, so git's own diff output (renames) is what is tested."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        (self.repo / "server" / "app").mkdir(parents=True)
        (self.repo / "docs").mkdir()
        (self.repo / "server" / "app" / "old.py").write_text("print('a')\n" * 20, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "c1")
        self.first = self.git("rev-parse", "--short", "HEAD").stdout.strip()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True)

    def decide(self) -> str:
        head = self.git("rev-parse", "HEAD").stdout.strip()
        return dc.decide(self.first, head, lambda *a: subprocess.run(["git", *a], cwd=self.repo, capture_output=True,
                                                                    text=True))[0]

    def test_runtime_file_moved_into_docs_deploys(self) -> None:
        self.git("mv", "server/app/old.py", "docs/old.py")
        self.git("commit", "-qm", "move")
        self.assertEqual(self.decide(), "deploy")

    def test_docs_file_added_skips(self) -> None:
        (self.repo / "docs" / "note.md").write_text("note\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "docs")
        self.assertEqual(self.decide(), "skip")


if __name__ == "__main__":
    unittest.main()
