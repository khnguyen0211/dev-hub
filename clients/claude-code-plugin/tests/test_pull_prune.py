"""`devhub pull` names the files that left the server, and `--prune` removes them when nothing is lost (plan 009 D5.2)."""

import io
import json
import os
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
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(cmd_pull(self.client, Out(True), self.root, folder, None, None, False, prune), 0)
        self.said = stderr.getvalue()
        return dict(json.loads(stdout.getvalue()))

    def serve(self, content: str, path: str, version: int) -> None:
        """The server's newest file at `path`; a download writes it."""
        target = self.root / "served.tmp"
        target.write_text(content, encoding="utf-8")
        self.remote[path] = {"version": version, "sha256": sha256_of(target)}
        target.unlink()
        self.client.download.side_effect = lambda _r, target, _s, **_: target.write_text(content, encoding="utf-8")

    def test_a_newer_file_replaces_the_one_this_folder_had(self) -> None:
        self.write("a.md", "v1", synced=True, on_server=True)
        self.serve("v2", "a.md", 2)
        self.assertEqual(self.pull()["downloaded"], ["a.md"])
        self.assertEqual((self.root / "a.md").read_text(), "v2")

    def test_the_only_copy_is_never_overwritten(self) -> None:
        """The server was restored from a backup, or is another one with a project of this name: it lacks what is here."""
        self.write("a.md", "v5", synced=True, on_server=True)
        for history in ([{"version": 4, "sha256": "f" * 64, "deleted": False}], None):
            self.history = {"a.md": history} if history else {}
            self.serve("v4", "a.md", 4)
            data = self.pull()
            self.assertEqual((data["kept"], data["downloaded"]), (["a.md"], []))
            self.assertEqual((self.root / "a.md").read_text(), "v5")

    def test_a_name_taken_over_brings_no_version_number_with_it(self) -> None:
        """`Plan.md` v1 became `plan.md`, whose v1 is somebody else's newer text: a push from here must be stale."""
        self.write("Plan.md", "A", synced=True, on_server=True)
        if not (self.root / "plan.md").exists():
            self.skipTest("two spellings are two files on this disk")
        self.history = {"Plan.md": [DELETED, self.history["Plan.md"][0]], "plan.md": []}
        self.remote = {}
        self.serve("B", "plan.md", 1)
        self.history["plan.md"] = [{**self.remote["plan.md"], "deleted": False}]
        self.assertEqual(self.pull()["kept"], ["plan.md"])
        self.assertEqual(self.push()[1]["files"][0]["path"], "plan.md")
        self.assertIsNone(self.sent[-1]["files"][0]["base_version"])  # the server refuses it: stale_base

    def test_a_folder_in_use_keeps_its_spelling_and_the_pull_goes_on(self) -> None:
        self.write("Notes/a.md", "x", synced=True, on_server=True)
        stored = self.history["Notes/a.md"][0]
        self.remote = {"notes/a.md": self.remote["Notes/a.md"]}
        self.history = {"Notes/a.md": [DELETED, stored], "notes/a.md": [stored]}
        if not (self.root / "notes/a.md").exists():
            self.skipTest("two spellings are two files on this disk")
        self.serve("new", "b.md", 1)
        with mock.patch.object(os, "rename", side_effect=PermissionError(13, "Access is denied")):
            data = self.pull(prune=True)
        self.assertEqual((data["downloaded"], data["unchanged"], data["pruned"]), (["b.md"], 1, []))
        self.assertIn("Notes/a.md keeps its spelling here", self.said)
        self.assertEqual(self.pull("notes")["unchanged"], 1)  # and the next pull takes it over
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.lower() == "notes"], ["notes"])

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
