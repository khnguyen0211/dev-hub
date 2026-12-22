"""`devhub push` prints the folders a push created, and `devhub mkdir` no longer takes --open (plan 005 D4.4)."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli import main as cli
from devhub_cli.commands_files import cmd_mkdir, push_files
from devhub_cli.config import write_binding
from devhub_cli.listing import list_files
from devhub_cli.output import Out


def _result(**extra: Any) -> dict[str, Any]:
    return {"revision": 1, "dry_run": False, "files": [{"path": "Logs/a.log", "action": "add", "version": 1}], **extra}


class PushOutputTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "Logs").mkdir()
        (self.root / "Logs" / "a.log").write_text("x", encoding="utf-8")
        self.binding = write_binding(self.root, "sample-project")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _push(self, result: dict[str, Any], dry_run: bool = False) -> str:
        self.binding.files.clear()  # each push is the first one
        client = mock.Mock()
        client.get.return_value = {"revision": 0, "files": [], "next_cursor": None}
        client.multipart.return_value = result
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            push_files(client, Out(False), self.binding, list_files(self.root).files, "m", dry_run)
        return stdout.getvalue()

    def test_created_folders_are_printed(self) -> None:
        text = self._push(_result(created_folders=["Logs", "Logs/FITS-782"]))
        self.assertIn("created folders: Logs, Logs/FITS-782", text)

    def test_a_dry_run_names_the_folders_to_create(self) -> None:
        text = self._push({**_result(created_folders=["Logs"]), "revision": None, "dry_run": True}, dry_run=True)
        self.assertIn("folders to create: Logs", text)

    def test_nothing_is_printed_without_created_folders(self) -> None:
        for result in (_result(created_folders=[]), _result()):  # empty, or a 0.2.0 server without the field
            self.assertNotIn("folders", self._push(result))


class MkdirTest(unittest.TestCase):
    def test_open_is_refused_by_the_parser(self) -> None:
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            cli.main(["mkdir", "tmp", "--open"])
        self.assertEqual(raised.exception.code, 2)

    def test_mkdir_sends_no_open_flag(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            write_binding(Path(temp), "sample-project")
            client = mock.Mock()
            client.post.return_value = {"path": "a/b"}
            with redirect_stdout(io.StringIO()) as stdout:
                cmd_mkdir(client, Out(False), Path(temp), "a/b", "", ".md")
        path, body = client.post.call_args.args
        self.assertEqual(path, "/api/v1/projects/sample-project/folders")
        self.assertEqual(body, {"path": "a/b", "description": "", "allowed_extensions": [".md"]})
        self.assertEqual(stdout.getvalue().strip(), "Created folder a/b/ in sample-project.")


if __name__ == "__main__":
    unittest.main()
