"""ADR 0031: a pull never plants a file that a program on this PC obeys by itself, unless the user names it."""

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli import main as cli
from devhub_cli.command_pull import cmd_pull
from devhub_cli.commands_builds_runs import cmd_pull_build, cmd_pull_run
from devhub_cli.http import ApiError
from devhub_cli.output import Out
from devhub_cli.tool_files import NotOneName, ToolFiles
from tests.test_push_plan import Folder

HOOKS = ".claude/settings.json"
OBEYED = [HOOKS, ".claude/hooks/x.py", "CLAUDE.md", "docs/claude.md", "sub/.CLAUDE/skills/a/SKILL.md", "AGENTS.md",
          ".mcp.json", ".vscode/tasks.json", ".cursor/rules/a.mdc", ".github/copilot-instructions.md", ".envrc",
          ".husky/pre-commit", "lefthook.toml", ".lefthook-local.yml", "sub/a.code-workspace",
          ".githooks/post-commit", "QWEN.md",
          ".claude./settings.json", "CLAUDE.md.", ".cla\u200bude/settings.json"]
OF_GIT = [".git/hooks/pre-commit", ".GIT/config", "sub/.git", ".git./hooks/post-checkout", ".dev-hub/state.json",
          ".dev-hub.json", "HEAD", "notes/head"]  # HEAD: without it no folder is a repository for git
PLAIN = ["knowledge/claude.md.txt", "docs/claude-notes.md", "git/a.md", ".gitignore", "claude/settings.json", "HEAD/a.md",
         "docs/head.md", "docs/lefthook.md", "hooks/a.md", "config", "a.md"]


class Pull(Folder):
    def setUp(self) -> None:
        super().setUp()
        self.client.download.side_effect = lambda _r, target, _s, **_: target.write_text("from the server")

    def serve(self, *paths: str) -> None:
        self.remote = {p: {"version": 1, "sha256": "f" * 64} for p in paths}

    def pull(self, allowed: tuple[str, ...] = (), force: bool = False) -> dict[str, Any]:
        with redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(cmd_pull(self.client, Out(True), self.root, None, None, None, force, allowed=allowed), 0)
        return dict(json.loads(stdout.getvalue()))

    def on_disk(self) -> list[str]:
        own = (".dev-hub/", ".dev-hub.json")
        found = (p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file())
        return sorted(p for p in found if not p.startswith(own))

    def test_files_a_program_obeys_are_left_out_and_named(self) -> None:
        for path in OBEYED + OF_GIT:
            with self.subTest(path=path):
                self.serve(path, "notes/a.md")
                data = self.pull(force=True)
                self.assertEqual((data["downloaded"], data["left_out"]), (["notes/a.md"], [path]))
                self.assertEqual(self.on_disk(), ["notes/a.md"])

    def test_other_files_arrive(self) -> None:
        self.serve(*PLAIN)
        self.assertEqual((self.pull()["left_out"], self.on_disk()), ([], sorted(PLAIN)))

    def test_the_user_takes_a_file_or_a_folder_by_name(self) -> None:
        self.serve(HOOKS, ".claude/hooks/x.py", "CLAUDE.md", "sub/CLAUDE.md")
        data = self.pull(allowed=(".claude/", "claude.md"))
        self.assertEqual(data["downloaded"], [".claude/hooks/x.py", HOOKS, "CLAUDE.md"])
        self.assertEqual(data["left_out"], ["sub/CLAUDE.md"])

    def test_no_name_takes_a_file_of_git_or_every_file(self) -> None:
        self.serve(".git/hooks/pre-commit", ".dev-hub.json", "CLAUDE.md")
        data = self.pull(allowed=(".git", ".git/hooks/pre-commit", ".dev-hub.json"))
        self.assertEqual((data["downloaded"], len(data["left_out"])), ([], 3))
        for everything in ("", ".", "/", "./"):
            with self.subTest(everything=everything), self.assertRaises(NotOneName) as refused:
                self.pull(allowed=(everything,))
        self.assertEqual(refused.exception.code, 2)
        self.assertIn("--allow-tool-file CLAUDE.md", refused.exception.data()["fix"])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_no_pulled_folder_is_a_repository_that_runs_a_command(self) -> None:
        self.serve("notes/HEAD", "notes/config", "notes/objects/a.md", "notes/refs/a.md")
        self.assertEqual(self.pull()["left_out"], ["notes/HEAD"])
        asked = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=self.root / "notes", capture_output=True, text=True,
                               env={**os.environ, "GIT_CEILING_DIRECTORIES": str(self.root.parent)})
        self.assertNotEqual(asked.returncode, 0, asked.stdout)

    def test_a_head_on_the_disk_makes_gits_other_names_dangerous(self) -> None:
        self.write("notes/HEAD", "ref: refs/heads/main")
        self.write("mirror.git/HEAD", "ref: refs/heads/main")
        self.serve("notes/config", "notes/refs/a.md", "notes/a.md", "mirror.git/hooks/post-receive", "other/config")
        data = self.pull(allowed=("notes", "mirror.git"))
        self.assertEqual(data["downloaded"], ["notes/a.md", "other/config"])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_the_folder_git_takes_its_hooks_from(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        subprocess.run(["git", "config", "core.hooksPath", "sub/tools"], cwd=self.root, check=True)
        self.serve("sub/tools/post-commit", "sub/other/post-commit")
        self.assertEqual(self.pull()["left_out"], ["sub/tools/post-commit"])
        (self.root / "sub").mkdir(exist_ok=True)
        self.assertTrue(ToolFiles().leaves_out(self.root / "sub", "tools/post-commit"))  # bound below the top
        self.assertEqual(self.pull(allowed=("sub/tools",))["left_out"], [])

    def test_a_file_already_here_is_not_changed_and_an_equal_one_is_unchanged(self) -> None:
        self.write("CLAUDE.md", "mine", synced=True, on_server=True)
        self.assertEqual((self.pull()["unchanged"], self.pull()["left_out"]), (1, []))
        self.remote["CLAUDE.md"] = {"version": 2, "sha256": "f" * 64}
        self.assertEqual(self.pull(force=True)["left_out"], ["CLAUDE.md"])
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "mine")

    @unittest.skipUnless(os.name == "nt", "short names are of Windows")
    def test_a_short_name_of_a_folder_that_exists_is_seen_through(self) -> None:
        import ctypes

        (self.root / ".claude").mkdir()
        short = ctypes.create_unicode_buffer(500)
        ctypes.windll.kernel32.GetShortPathNameW(str(self.root / ".claude"), short, 500)
        name = Path(short.value).name
        if name.lower() == ".claude":
            self.skipTest("this disk makes no short names")
        self.serve(f"{name}/settings.json")
        self.assertEqual((self.pull()["left_out"], self.on_disk()), ([f"{name}/settings.json"], []))

    def test_the_text_answer_says_how_to_take_it(self) -> None:
        self.serve("CLAUDE.md", ".git/config")
        with redirect_stdout(io.StringIO()) as stdout:
            cmd_pull(self.client, Out(False), self.root, None, None, None, False)
        self.assertIn("--allow-tool-file CLAUDE.md", stdout.getvalue())
        self.assertNotIn("--allow-tool-file .git", stdout.getvalue())


class PullRecords(unittest.TestCase):
    """The files of a build and a run lie in a folder of the working copy, where an agent reads a CLAUDE.md too."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        files = [{"name": n, "size": 1, "sha256": "f" * 64} for n in ("a.log", "CLAUDE.md", ".mcp.json", ".git")]
        self.record = {"version": "1.0.0", "revision": 1, "number": 7, "name": "r", "status": "fail", "build": None,
                       "files": files}
        self.client = mock.Mock(url="https://hub.example.com")
        self.client.get.side_effect = lambda route, **_: {**self.record, "build": self.record} if "/builds/" in route \
            else self.record

        def write(_route: str, target: Path, _sha: str) -> None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x")

        self.client.download.side_effect = write

    def run_both(self, allowed: tuple[str, ...]) -> list[list[str]]:
        got = []
        for command, which, folder in ((cmd_pull_build, "1.0.0", "1.0.0"), (cmd_pull_run, 7, "run-7")):
            dest = self.root / f"{command.__name__}{len(allowed)}"
            with redirect_stdout(io.StringIO()) as stdout:
                command(self.client, Out(True), self.root, "p", which, str(dest), allowed)  # type: ignore[operator]
            here = sorted(p.name for p in (dest / folder).iterdir())
            left = json.loads(stdout.getvalue())["left_out"]
            self.assertEqual(sorted(here + left), [".git", ".mcp.json", "CLAUDE.md", "a.log"])
            got.append(here)
        return got

    def test_they_are_left_out_unless_named(self) -> None:
        self.assertEqual(self.run_both(()), [["a.log"]] * 2)
        self.assertEqual(self.run_both(("CLAUDE.md", ".git")), [["CLAUDE.md", "a.log"]] * 2)


class Arguments(unittest.TestCase):
    def test_every_pull_command_takes_the_option(self) -> None:
        for command in ("pull", "pull-build", "pull-run"):
            args = cli.build_parser().parse_args([command, "--allow-tool-file", "CLAUDE.md", "--allow-tool-file", ".vscode"])
            self.assertEqual(args.allow_tool_file, ["CLAUDE.md", ".vscode"])


class PushAfterTest(Folder):
    """A pull left the newer CLAUDE.md out: that must not stop the push of the other files."""

    def setUp(self) -> None:
        super().setUp()
        self.write("CLAUDE.md", "v1", synced=True, on_server=True)
        self.remote["CLAUDE.md"] = {"version": 2, "sha256": "0" * 64}
        self.write("notes.md", "new")

    def test_an_unchanged_one_is_left_out_and_named(self) -> None:
        _, data, said = self.push()
        self.assertEqual((self.paths_sent(), data["left_out"]), (["notes.md"], ["CLAUDE.md"]))
        self.assertIn("--allow-tool-file", said)

    def test_an_older_one_on_the_server_is_not_called_newer(self) -> None:
        self.remote["CLAUDE.md"] = {"version": 0, "sha256": "0" * 64}  # a server restored from an older backup
        self.assertEqual((self.push()[1]["left_out"], self.paths_sent()), ([], ["CLAUDE.md", "notes.md"]))

    def test_the_advice_for_a_file_that_is_never_pulled(self) -> None:
        self.write("HEAD", "v1", synced=True, on_server=True)
        self.remote = {"HEAD": {"version": 2, "sha256": "0" * 64}}
        said = self.push(["HEAD"])[2]
        self.assertTrue("never pulled" in said and "--allow-tool-file" not in said, said)

    def test_one_changed_here_is_sent_and_the_refusal_says_how_to_go_on(self) -> None:
        self.write("CLAUDE.md", "mine")
        problem = {"path": "CLAUDE.md", "code": "stale_base", "message": "newer", "fix": "read it"}
        self.client.multipart.side_effect = ApiError(409, "conflict", "stale", {"problems": [problem]})
        with self.assertRaises(ApiError) as refused:
            self.push()
        self.assertIn("leaves out CLAUDE.md", refused.exception.hints[-1])


if __name__ == "__main__":
    unittest.main()
