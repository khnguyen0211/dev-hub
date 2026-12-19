"""`devhub status` names the commit the server runs when it says one (plan 005 FR-16, plugin 0.3.1)."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from devhub_cli.commands_files import cmd_status
from devhub_cli.output import Out

ME = {"name": "An Tran", "device": {"name": "dev-pc"}}


def _status(meta: dict[str, Any], as_json: bool) -> str:
    client = mock.Mock(url="https://dev-hub.cloud")
    client.get.side_effect = lambda path, *a, **k: meta if path == "/api/v1/meta" else ME
    stdout = io.StringIO()
    with tempfile.TemporaryDirectory() as folder, redirect_stdout(stdout):  # an unbound folder
        cmd_status(client, Out(as_json), Path(folder))
    return stdout.getvalue()


class StatusTest(unittest.TestCase):
    def test_the_commit_is_printed_and_in_json(self) -> None:
        meta = {"server_version": "0.3.0", "commit": "c650089"}
        self.assertIn("Server https://dev-hub.cloud (version 0.3.0, commit c650089) as An Tran @ dev-pc.",
                      _status(meta, False))
        self.assertEqual(json.loads(_status(meta, True))["server_commit"], "c650089")

    def test_a_server_without_a_commit_shows_the_version_alone(self) -> None:
        for meta in ({"server_version": "0.2.0"}, {"server_version": "0.3.0", "commit": None}):
            with self.subTest(meta=meta):
                text = _status(meta, False)
                self.assertIn(f"(version {meta['server_version']}) as An Tran", text)
                self.assertIsNone(json.loads(_status(meta, True))["server_commit"])


if __name__ == "__main__":
    unittest.main()
