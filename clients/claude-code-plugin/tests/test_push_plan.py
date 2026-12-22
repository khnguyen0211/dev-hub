"""A push never brings back a file that was deleted or moved on the server (plan 009 D5.2, FR-7)."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli.commands_files import cmd_init, cmd_push, cmd_status
from devhub_cli.config import load_binding, write_binding
from devhub_cli.listing import list_files, sha256_of
from devhub_cli.output import Out
from devhub_cli.push_plan import plan_local


class Folder(unittest.TestCase):
    """A bound folder and a server that knows `remote`; what `multipart` sends is in `sent`."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.remote: dict[str, dict[str, Any]] = {}
        self.client = mock.Mock(url="https://hub.example.com")
        self.client.get.side_effect = self.answer
        self.client.multipart.side_effect = self.store
        self.sent: list[dict[str, Any]] = []
        write_binding(self.root, "sample-project")

    def answer(self, path: str, **_: Any) -> Any:
        if path.endswith("/tree"):
            files = [{"path": p, **entry} for p, entry in self.remote.items()]
            return {"revision": 5, "files": files, "next_cursor": None}
        return {"name": "An Tran", "device": {"name": "dev-pc"}, "server_version": "0.3.2", "role": "owner"}

    def store(self, _path: str, _field: str, manifest: dict[str, Any], _uploads: Any) -> dict[str, Any]:
        self.sent.append(manifest)
        files = [{"path": f["path"], "action": "add", "version": 1} for f in manifest["files"]]
        return {"revision": 6, "files": files, "created_folders": []}

    def write(self, path: str, content: str, synced: bool = False, on_server: bool = False) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        if synced:
            binding = load_binding(self.root)
            binding.remember(path, 1, sha256_of(target))
            binding.save_state()
        if on_server:
            self.remote[path] = {"version": 1, "sha256": sha256_of(target)}

    def push(self, **options: Any) -> tuple[int, dict[str, Any], str]:
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            code = cmd_push(self.client, Out(True), self.root, [], "m", False, **options)
        return code, json.loads(stdout.getvalue()), stderr.getvalue()

    def paths_sent(self) -> list[str]:
        return [f["path"] for f in self.sent[-1]["files"]] if self.sent else []


class PushTest(Folder):
    def test_a_file_deleted_on_the_server_is_left_out_and_named(self) -> None:
        self.write("notes/old.md", "old", synced=True)
        self.write("notes/new.md", "new")
        code, data, said = self.push()
        self.assertEqual((code, self.paths_sent(), data["removed_on_server"]), (0, ["notes/new.md"], ["notes/old.md"]))
        self.assertEqual(said.splitlines(), [
            "not pushed (deleted or moved on the server since your last sync): notes/old.md",
            "Remove them here with devhub pull --prune, or send them again with devhub push --restore."])

    def test_a_file_moved_on_the_server_does_not_come_back_under_its_old_name(self) -> None:
        self.write("notes/bench.txt", "motor", synced=True)
        self.remote["notes/motor.txt"] = {"version": 1, "sha256": sha256_of(self.root / "notes/bench.txt")}
        code, data, _ = self.push()
        self.assertEqual((code, self.sent, data["removed_on_server"]), (0, [], ["notes/bench.txt"]))

    def test_a_removed_file_that_was_changed_here_is_left_out_too(self) -> None:
        self.write("a.md", "as synced", synced=True)
        self.write("a.md", "changed here")
        self.assertEqual(self.push()[1]["removed_on_server"], ["a.md"])

    def test_only_removed_files_is_a_success_that_says_so(self) -> None:
        self.write("a.md", "x", synced=True)
        code, data, _ = self.push()
        self.assertEqual((code, data), (0, {"revision": None, "files": [], "removed_on_server": ["a.md"]}))

    def test_restore_sends_it_again_as_a_new_file(self) -> None:
        self.write("a.md", "x", synced=True)
        code, data, said = self.push(restore=True)
        self.assertEqual((code, data["removed_on_server"], said), (0, [], ""))
        self.assertEqual([(f["path"], f["base_version"]) for f in self.sent[-1]["files"]], [("a.md", None)])

    def test_a_file_never_synced_is_new(self) -> None:
        self.write("a.md", "x")
        self.push()
        self.assertEqual(self.paths_sent(), ["a.md"])

    def test_a_folder_bound_to_another_project_sends_everything(self) -> None:
        self.write("a.md", "x", synced=True)
        write_binding(self.root, "other-project")
        self.push()
        self.assertEqual(self.paths_sent(), ["a.md"])

    def test_a_name_whose_letter_case_changed_on_the_server_is_not_removed(self) -> None:
        self.write("Notes/a.md", "x", synced=True)
        self.remote["notes/a.md"] = {"version": 2, "sha256": "f" * 64}
        plan = plan_local(load_binding(self.root), list_files(self.root).files, self.remote)
        self.assertEqual([i["action"] for i in plan["items"]], ["add"])  # the server refuses it and names the spelling


class OtherCommandsTest(Folder):
    def test_status_counts_and_lists_removed_files(self) -> None:
        self.write("a.md", "x", synced=True)
        with redirect_stdout(io.StringIO()) as stdout:
            cmd_status(self.client, Out(False), self.root)
        self.assertIn("Local changes: 1 removed.", stdout.getvalue())
        self.assertIn("removed   a.md", stdout.getvalue())

    def test_init_after_the_project_was_deleted_sends_every_file(self) -> None:
        self.write("a.md", "x", synced=True)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            cmd_init(self.client, Out(True), "sample-project", str(self.root), "", True)
        self.assertEqual(self.paths_sent(), ["a.md"])


if __name__ == "__main__":
    unittest.main()
