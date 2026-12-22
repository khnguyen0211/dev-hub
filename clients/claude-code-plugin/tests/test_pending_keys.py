"""`devhub push-run` after a lost answer stores one run; after an answer it stores another (plan 009 D5.3, FR-8)."""

import io
import json
import os
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from devhub_cli import pending_keys
from devhub_cli.commands_builds_runs import cmd_push_run
from devhub_cli.http import ApiError, Client, Unreachable
from devhub_cli.output import Out
from tests.fake_hub import ScriptedHub, private_home
from tests.test_http_client import FixedToken

RUN = {"number": 1, "name": "bench", "status": "pass", "build": None, "error_count": 0, "files": []}
LOST = ["lost"] * 3


class PushRunTest(unittest.TestCase):
    def setUp(self) -> None:
        private_home(self)
        self.hub = ScriptedHub()
        self.addCleanup(self.hub.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "a.log").write_text("INFO\n")
        self.said = ""

    def push(self, name: str = "bench") -> None:
        client = Client(FixedToken(self.hub.url), sleep=lambda _: None)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr:
            try:
                cmd_push_run(client, Out(True), self.folder, "sample-project", name, None, "pass", "", [], ["a.log"])
            finally:
                self.said = stderr.getvalue()

    def test_the_command_repeated_after_three_lost_answers_sends_the_same_key(self) -> None:
        self.hub.script = [*LOST, (201, RUN), (201, RUN)]
        with self.assertRaises(Unreachable):
            self.push()
        self.push()  # the user repeats it: one run on the server
        self.assertEqual(len(set(self.hub.keys)), 1)
        self.push()  # and later pushes another run with the same words
        self.assertEqual(len(set(self.hub.keys)), 2)
        self.assertEqual(json.loads(pending_keys.pending_path().read_text()), {})

    def test_another_run_or_a_changed_file_has_another_key(self) -> None:
        self.hub.script = [*LOST, *LOST, *LOST]
        for change in (lambda: None, lambda: None, lambda: os.utime(self.folder / "a.log", ns=(1, 1))):
            change()
            with self.assertRaises(Unreachable):
                self.push("bench" if len(self.hub.keys) != 3 else "other")
        self.assertEqual(len(set(self.hub.keys)), 3)

    def test_a_refusal_ends_the_upload_and_a_server_error_does_not(self) -> None:
        for status, keys in ((422, 2), (500, 1)):
            self.hub.keys, self.hub.script = [], [(status, {"error": {"code": "x", "message": "No."}}), (201, RUN)]
            with self.assertRaises(ApiError):
                self.push()
            self.push()
            self.assertEqual(len(set(self.hub.keys)), keys, status)

    def test_a_damaged_file_warns_and_the_upload_goes_on(self) -> None:
        path = pending_keys.pending_path()
        path.parent.mkdir(parents=True)
        for damaged in ("{broken", "[]", '{"a": 1}', '{"a": {"key": "k"}}'):
            path.write_text(damaged)
            self.hub.script = [(201, RUN)]
            self.push()
            self.assertIn("is damaged and starts anew", self.said, damaged)
            self.assertEqual(json.loads(path.read_text()), {})

    def test_a_folder_that_cannot_be_written_warns_and_the_upload_goes_on(self) -> None:
        pending_keys.pending_path().parent.write_text("a file where the folder should be")
        self.hub.script = [(201, RUN)]
        self.push()
        self.assertIn("warning:", self.said)
        self.assertEqual(len(self.hub.keys), 1)

    def test_keys_older_than_a_week_are_dropped_and_no_secret_is_kept(self) -> None:
        path = pending_keys.pending_path()
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"old": {"key": "cli-old", "at": time.time() - 8 * 86400}}))
        self.hub.script = [*LOST]
        with self.assertRaises(Unreachable):
            self.push()
        kept = json.loads(path.read_text())
        self.assertEqual([entry["key"] for entry in kept.values()], [self.hub.keys[0]])
        self.assertNotIn("dha_", path.read_text())


if __name__ == "__main__":
    unittest.main()
