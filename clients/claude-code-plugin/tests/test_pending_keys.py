"""`devhub push-run` after a lost answer stores one run; after an answer it stores another (plan 009 D5.3, FR-8)."""

import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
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
        self.assertEqual(list(pending_keys.pending_folder().iterdir()), [])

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

    def test_a_damaged_key_warns_and_the_upload_goes_on(self) -> None:
        folder = pending_keys.pending_folder()
        self.hub.script = [*LOST]
        with self.assertRaises(Unreachable):
            self.push()
        (kept,) = folder.iterdir()
        for damaged in (b"", b"cli-short", b"\xff\xfe", b"dha_something-else"):
            kept.write_bytes(damaged)
            self.hub.script = [(201, RUN)]
            self.push()
            self.assertIn("warning:", self.said, damaged)
            self.assertNotIn("dha_", self.said)
            self.assertEqual(list(folder.iterdir()), [])
            self.assertRegex(self.hub.keys[-1], r"^cli-[0-9a-f]{32}$")

    def test_a_folder_that_cannot_be_written_warns_and_the_upload_goes_on(self) -> None:
        pending_keys.pending_folder().parent.write_text("a file where the folder should be")
        self.hub.script = [(201, RUN)]
        self.push()
        self.assertIn("warning:", self.said)
        self.assertEqual(len(self.hub.keys), 1)

    def test_keys_older_than_a_week_are_dropped(self) -> None:
        folder = pending_keys.pending_folder()
        folder.mkdir(parents=True)
        for name, age in (("old", 8), ("young", 6)):
            (folder / name).write_text("cli-" + "0" * 32)
            os.utime(folder / name, (time.time() - age * 86400,) * 2)
        pending_keys.take("new")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["new", "young"])

    def test_commands_at_the_same_time_keep_every_key(self) -> None:
        code = ("import sys; from devhub_cli import pending_keys as k\n"
                "for n in range(25): print(n, k.take(f'{sys.argv[1]}-{n}'))\n"
                "for n in range(0, 25, 2): k.done(f'{sys.argv[1]}-{n}')")
        running = [subprocess.Popen([sys.executable, "-c", code, str(p)], cwd=Path(__file__).parents[1], text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE) for p in range(6)]
        for number, process in enumerate(running):
            printed, said = process.communicate(timeout=60)
            self.assertEqual((process.returncode, said), (0, ""))
            for line in printed.splitlines():
                n, key = line.split()
                kept = pending_keys.pending_folder() / f"{number}-{n}"
                self.assertEqual(kept.read_text() if kept.exists() else None, key if int(n) % 2 else None)

    def test_the_same_command_started_twice_at_once_gets_one_key(self) -> None:
        for n in range(20):
            start = threading.Barrier(4)

            def take(upload: str = f"same-{n}", start: threading.Barrier = start) -> str:
                start.wait()
                return pending_keys.take(upload)

            with ThreadPoolExecutor(4) as pool:
                keys = {done.result() for done in [pool.submit(take) for _ in range(4)]}
            self.assertEqual(len(keys), 1)
        self.assertEqual(len(list(pending_keys.pending_folder().iterdir())), 20)  # no temporary file is left


if __name__ == "__main__":
    unittest.main()
