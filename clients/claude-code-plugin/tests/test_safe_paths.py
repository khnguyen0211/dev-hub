"""Unit tests: paths that come from the server never write outside the chosen folder (trust boundary)."""

import os
import tempfile
import unittest
from pathlib import Path

from devhub_cli.config import CliError, server_from
from devhub_cli.safe_paths import safe_target


class SafeTargetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "bound"
        self.root.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_normal_relative_paths_stay_inside(self) -> None:
        target = safe_target(self.root, "knowledge/flow.md")
        self.assertEqual(target, self.root / "knowledge" / "flow.md")

    def test_escaping_or_absolute_paths_are_refused(self) -> None:
        for path in ["../x", "a/../../x", "/etc/x", "C:/evil", "C:evil", "a\\b", "", "a//b", "./a", "a/", "x\x00y"]:
            with self.subTest(path=path), self.assertRaises(CliError):
                safe_target(self.root, path)

    def test_single_name_mode_refuses_folders(self) -> None:
        self.assertEqual(safe_target(self.root, "Setup.msi", single=True), self.root / "Setup.msi")
        with self.assertRaises(CliError):
            safe_target(self.root, "sub/Setup.msi", single=True)

    @unittest.skipIf(os.name == "nt" and not hasattr(os, "symlink"), "no symlinks")
    def test_a_linked_parent_folder_is_refused(self) -> None:
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        try:
            (self.root / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("creating symlinks needs a privilege here")
        with self.assertRaises(CliError):
            safe_target(self.root, "link/x.txt")


class PullTest(unittest.TestCase):
    """Review finding: `devhub pull` wrote a server path `../escaped.txt` outside the bound folder."""

    def test_pull_refuses_a_path_that_leaves_the_bound_folder(self) -> None:
        from unittest import mock

        from devhub_cli.commands_files import cmd_pull
        from devhub_cli.config import write_binding
        from devhub_cli.output import Out

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "bound"
            root.mkdir()
            write_binding(root, "sample-project")
            client = mock.Mock()
            remote = {"../escaped.txt": {"sha256": "0" * 64, "version": 1}}
            with mock.patch("devhub_cli.commands_files.remote_tree", return_value=(1, remote)), \
                    self.assertRaises(CliError):
                cmd_pull(client, Out(as_json=True), root, None, None, None, force=False)
            client.download.assert_not_called()
            self.assertFalse((Path(tmp) / "escaped.txt").exists())


class TransportTest(unittest.TestCase):
    def test_plain_http_only_for_this_machine(self) -> None:
        for url in ["http://localhost:8080", "http://127.0.0.1:8765", "https://hub.example.com"]:
            with self.subTest(url=url):
                self.assertTrue(server_from(url, "dh_x").url)
        with self.assertRaises(CliError):
            server_from("http://hub.example.com", "dh_x")


if __name__ == "__main__":
    unittest.main()
