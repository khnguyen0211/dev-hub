"""A push never brings back a file that was deleted or moved on the server (plan 009 D5.2, FR-7)."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli.commands_files import cmd_bind, cmd_init, cmd_push, cmd_status
from devhub_cli.config import load_binding, write_binding
from devhub_cli.http import ApiError
from devhub_cli.listing import sha256_of
from devhub_cli.output import Out
from devhub_cli.push_plan import left_server


class Folder(unittest.TestCase):
    """A bound folder and a server that knows `remote`; what `multipart` sends is in `sent`."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.remote: dict[str, dict[str, Any]] = {}
        self.history: dict[str, list[dict[str, Any]]] = {}  # newest first, as the server answers
        self.client = mock.Mock(url="https://hub.example.com")
        self.client.get.side_effect = self.answer
        self.client.multipart.side_effect = self.store
        self.sent: list[dict[str, Any]] = []
        write_binding(self.root, "sample-project")

    def versions(self, path: str) -> list[dict[str, Any]]:
        if path not in self.history:
            raise ApiError(404, "not_found", f"{path} has never existed.")
        return self.history[path]

    def answer(self, route: str, /, **query: Any) -> Any:
        if route.endswith("/files/versions"):
            return self.versions(query["path"])
        if route.endswith("/tree"):
            files = [{"path": p, **entry} for p, entry in self.remote.items()]
            return {"revision": 5, "files": files, "next_cursor": None}
        return {"name": "An Tran", "device": {"name": "dev-pc"}, "server_version": "0.3.2", "role": "owner"}

    def store(self, _path: str, _field: str, manifest: dict[str, Any], _uploads: Any) -> dict[str, Any]:
        self.sent.append(manifest)
        files = [{"path": f["path"], "action": "add", "version": 1} for f in manifest["files"]]
        return {"revision": 6, "files": files, "created_folders": []}

    def write(self, path: str, content: str, synced: bool = False, on_server: bool = False) -> None:
        """A local file; `synced`: as this folder last had it, and deleted on the server unless `on_server`."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        if synced:
            binding = load_binding(self.root)
            binding.remember(path, 1, sha256_of(target))
            binding.save_state()
            stored = {"version": 1, "sha256": sha256_of(target), "deleted": False}
            gone = {"version": 2, "sha256": None, "deleted": True}
            self.history[path] = [stored] if on_server else [gone, stored]
        if on_server:
            self.remote[path] = {"version": 1, "sha256": sha256_of(target)}

    def push(self, paths: list[str] | None = None, **options: Any) -> tuple[int, dict[str, Any], str]:
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            code = cmd_push(self.client, Out(True), self.root, paths or [], "m", False, **options)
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
        self.assertEqual((code, data), (0, {"revision": None, "files": [], "removed_on_server": ["a.md"], "left_out": []}))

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
        state = self.root / ".dev-hub/state.json"
        for named in (True, False):  # plugins before 0.4.0 wrote no project into the state
            files = {"a.md": {"version": 1, "sha256": sha256_of(self.root / "a.md")}}
            state.write_text(json.dumps({"files": files, **({"project": "sample-project"} if named else {})}))
            with redirect_stdout(io.StringIO()):
                cmd_bind(self.client, Out(True), "other-project", str(self.root))
            self.assertEqual(load_binding(self.root).files, {})
            self.push()
            self.assertEqual(self.paths_sent(), ["a.md"])
            write_binding(self.root, "sample-project")

    def test_a_state_of_another_server_or_a_new_project_sends_everything(self) -> None:
        for path in ("a.md", "b.md"):
            self.write(path, "x", synced=True)
        self.history.clear()  # this server never had them
        code, data, said = self.push()
        self.assertEqual((code, self.paths_sent(), data["removed_on_server"], said), (0, ["a.md", "b.md"], [], ""))

    def test_a_path_that_held_other_content_there_is_sent(self) -> None:
        self.write("a.md", "x", synced=True)
        self.history["a.md"][1]["sha256"] = "f" * 64
        self.push()
        self.assertEqual(self.paths_sent(), ["a.md"])

    def test_two_spellings_of_one_file_are_not_a_removed_file(self) -> None:
        self.write("Notes/a.md", "x", synced=True)
        self.remote["notes/a.md"] = {"version": 2, "sha256": "f" * 64}
        one_file = (self.root / "notes/a.md").exists()  # Windows and macOS; on Linux the old spelling did leave
        left = left_server(self.client, load_binding(self.root), ["Notes/a.md"], self.remote)
        self.assertEqual(left, set() if one_file else {"Notes/a.md"})

    def test_a_renamed_folder_is_pushed_under_the_spelling_of_the_server(self) -> None:
        """git goes on listing `Notes/a.md` after the folder became `notes` on the server and here."""
        self.write("notes/a.md", "changed here")
        if not (self.root / "Notes/a.md").exists():
            self.skipTest("two spellings are two files on this disk")
        self.write("notes/new.md", "new")
        self.remote["notes/a.md"] = {"version": 1, "sha256": "f" * 64}
        binding = load_binding(self.root)
        binding.remember("notes/a.md", 1, "f" * 64)
        binding.save_state()
        with mock.patch("devhub_cli.listing._git_list", return_value=["Notes/a.md", "Notes/new.md"]):
            self.push()
            self.assertEqual([(f["path"], f["base_version"]) for f in self.sent[-1]["files"]],
                             [("notes/a.md", 1), ("notes/new.md", None)])
            self.push(paths=["notes"])
        self.assertEqual(self.paths_sent(), ["notes/a.md", "notes/new.md"])

    def test_a_file_that_left_under_the_new_spelling_does_not_come_back_under_the_old_one(self) -> None:
        self.write("plan.md", "x", synced=True)  # taken over by a pull, deleted on the server since
        if not (self.root / "Plan.md").exists():
            self.skipTest("two spellings are two files on this disk")
        with mock.patch("devhub_cli.listing._git_list", return_value=["Plan.md"]):
            self.assertEqual((self.push()[1]["removed_on_server"], self.sent), (["plan.md"], []))

    def test_removed_files_are_asked_for_once(self) -> None:
        for n in range(30):
            self.write(f"n{n}.md", "x", synced=True)
        asked = lambda: sum("/versions" in c.args[0] for c in self.client.get.call_args_list)  # noqa: E731
        self.assertEqual(len(self.push()[1]["removed_on_server"]), 30)
        first = asked()
        self.assertEqual(len(self.push()[1]["removed_on_server"]), 30)
        self.assertEqual((first, asked()), (30, 31))
        self.history.clear()  # another server: what is remembered is about the old one
        self.assertEqual((self.push()[1]["removed_on_server"], len(self.paths_sent())), ([], 30))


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
