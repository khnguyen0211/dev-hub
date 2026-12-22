"""`devhub pull` names the files that left the server, and `--prune` removes them when nothing is lost (plan 009 D5.2)."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import Any
from unittest import mock

from devhub_cli import auth
from devhub_cli import main as cli
from devhub_cli.command_pull import cmd_pull
from devhub_cli.config import CliError, load_binding
from devhub_cli.listing import sha256_of
from devhub_cli.output import Out
from devhub_cli.remote_tree import remote_tree
from tests.test_push_plan import Folder

DELETED = {"version": 2, "sha256": None, "deleted": True}


class PruneTest(Folder):
    def pull(self, folder: str | None = None, prune: bool = False) -> dict[str, Any]:
        with redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(cmd_pull(self.client, Out(True), self.root, folder, None, None, False, prune), 0)
        return dict(json.loads(stdout.getvalue()))

    def test_a_gone_file_is_listed_and_kept_without_prune(self) -> None:
        self.write("a.md", "x", synced=True)
        self.write("b.md", "y", synced=True, on_server=True)
        data = self.pull()
        self.assertEqual((data["gone"], data["pruned"], data["unchanged"]), (["a.md"], [], 1))
        self.assertTrue((self.root / "a.md").is_file())

    def test_prune_removes_an_unchanged_file_and_forgets_it(self) -> None:
        self.write("notes/a.md", "x", synced=True)
        data = self.pull(prune=True)
        self.assertEqual((data["gone"], data["pruned"]), ([], ["notes/a.md"]))
        self.assertFalse((self.root / "notes/a.md").exists())
        self.assertTrue((self.root / "notes").is_dir())  # folders are never deleted
        self.assertEqual(load_binding(self.root).synced("notes/a.md"), (None, None))

    def test_prune_keeps_a_file_changed_here(self) -> None:
        self.write("a.md", "x", synced=True)
        self.write("a.md", "my change")
        data = self.pull(prune=True)
        self.assertEqual((data["gone"], data["pruned"]), (["a.md"], []))
        self.assertEqual((self.root / "a.md").read_text(), "my change")

    def test_prune_never_touches_a_file_this_folder_did_not_sync(self) -> None:
        self.write("mine.md", "x")
        self.assertEqual(self.pull(prune=True)["pruned"], [])
        self.assertTrue((self.root / "mine.md").is_file())

    def test_only_the_asked_folder_is_pruned(self) -> None:
        for path in ("notes/a.md", "notes-old/b.md", "c.md"):
            self.write(path, "x", synced=True)
        self.assertEqual(self.pull("notes", prune=True)["pruned"], ["notes/a.md"])
        self.assertTrue((self.root / "notes-old/b.md").is_file() and (self.root / "c.md").is_file())

    def test_a_changed_letter_case_on_the_server_is_taken_over_and_later_deleted(self) -> None:
        self.write("Notes/a.md", "x", synced=True, on_server=True)
        stored = self.history["Notes/a.md"][0]
        self.remote = {"notes/a.md": self.remote["Notes/a.md"]}
        self.history = {"Notes/a.md": [DELETED, stored], "notes/a.md": [stored]}
        self.client.download.side_effect = lambda _r, target, sha, **_: target.write_text("x", encoding="utf-8")
        self.pull(prune=True)
        self.assertEqual([p.relative_to(self.root).as_posix() for p in self.root.rglob("a.md")], ["notes/a.md"])
        self.assertEqual(list(load_binding(self.root).files), ["notes/a.md"])
        self.remote, self.history["notes/a.md"] = {}, [DELETED, stored]
        self.assertEqual(self.pull(prune=True)["pruned"], ["notes/a.md"])
        self.assertEqual(load_binding(self.root).files, {})

    def test_nothing_is_deleted_when_the_server_never_had_the_files(self) -> None:
        """Another server with a project of this name, a project made again, a server restored from a backup."""
        for path in ("a.md", "b.md"):
            self.write(path, "x", synced=True)
        for history in ({}, {p: [DELETED, {"version": 1, "sha256": "f" * 64, "deleted": False}] for p in ("a.md", "b.md")}):
            self.history = history
            data = self.pull(prune=True)
            self.assertEqual((data["gone"], data["pruned"]), ([], []))
            self.assertTrue((self.root / "a.md").is_file() and (self.root / "b.md").is_file())

    def test_every_page_of_the_tree_is_of_one_revision(self) -> None:
        asked = []
        pages = [{"revision": 7, "files": [{"path": "a.md", "version": 1}], "next_cursor": "c"},
                 {"revision": 7, "files": [{"path": "z.md", "version": 1}], "next_cursor": None}]
        client = mock.Mock()
        client.get.side_effect = lambda _path, **query: (asked.append(query), pages[len(asked) - 1])[1]
        self.assertEqual(sorted(remote_tree(client, "sample-project", build="1.0.0")[1]), ["a.md", "z.md"])
        self.assertEqual([(q.get("build"), q.get("revision"), q["cursor"]) for q in asked],
                         [("1.0.0", None, None), (None, 7, "c")])

    def test_a_gone_file_that_is_not_here_is_forgotten(self) -> None:
        self.write("a.md", "x", synced=True)
        (self.root / "a.md").unlink()
        self.assertEqual(self.pull()["gone"], [])
        self.assertEqual(load_binding(self.root).files, {})

    def test_a_path_of_the_state_that_leaves_the_folder_stops_the_command(self) -> None:
        outside = self.root.parent / f"{self.root.name}-outside.md"
        outside.write_text("x", encoding="utf-8")
        self.addCleanup(outside.unlink)
        binding = load_binding(self.root)
        binding.remember(f"../{outside.name}", 1, sha256_of(outside))
        self.history[f"../{outside.name}"] = [DELETED, {"version": 1, "sha256": sha256_of(outside), "deleted": False}]
        binding.save_state()
        with self.assertRaises(CliError):
            self.pull(prune=True)
        self.assertTrue(outside.is_file())

    def test_prune_with_a_revision_or_a_build_is_a_usage_error(self) -> None:
        for at in (["--build", "1.0.0"], ["--revision", "3"]):
            with mock.patch.object(auth, "open_session"), redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(cli.main(["pull", "--prune", *at]), 2)
            self.assertIn("--prune compares with the newest files", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
