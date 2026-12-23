"""Unit tests (no server): secret filter, file listing, folders, binding and sync state, push planning, env."""

import tempfile
import unittest
from pathlib import Path

from devhub_cli.commands_builds_runs import parse_env
from devhub_cli.config import CliError, find_binding, load_binding, write_binding
from devhub_cli.listing import folders_of, is_secret, list_files, sha256_of
from devhub_cli.push_plan import plan_local


class SecretFilterTest(unittest.TestCase):
    def test_secret_files_are_recognised(self) -> None:
        for path in [".env", "config/.env.local", "deploy/prod.env", "keys/server.pem", "id_rsa", "a/id_ed25519.pub",
                     "secrets/token.txt", "app/credentials.json", "my-secret-notes.md", ".aws/config", "infra.tfstate"]:
            with self.subTest(path=path):
                self.assertTrue(is_secret(path))

    def test_normal_files_and_env_examples_pass(self) -> None:
        for path in ["knowledge/flow.md", ".env.example", "src/environment.ts", "docs/keys-overview.md", "README.md"]:
            with self.subTest(path=path):
                self.assertFalse(is_secret(path))


class ListingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, relative: str, content: bytes = b"x") -> None:
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def test_walk_lists_files_skips_tool_folders_secrets_and_own_files(self) -> None:
        self.write("knowledge/flow.md", b"# Flow\n")
        self.write("specs/a/b.txt")
        self.write("node_modules/x/index.js")
        self.write(".env", b"TOKEN=1")
        self.write(".dev-hub.json", b"{}")
        self.write(".dev-hub/state.json", b"{}")
        listing = list_files(self.root)
        self.assertEqual([f.path for f in listing.files], ["knowledge/flow.md", "specs/a/b.txt"])
        self.assertEqual(listing.secrets, [".env"])
        flow = listing.files[0]
        self.assertEqual((flow.size, flow.sha256), (7, sha256_of(self.root / "knowledge/flow.md")))

    def test_within_limits_the_listing_to_folders_and_files(self) -> None:
        self.write("knowledge/flow.md")
        self.write("knowledge-old/x.md")
        self.write("specs/a.md")
        self.assertEqual([f.path for f in list_files(self.root, ["knowledge"]).files], ["knowledge/flow.md"])
        self.assertEqual([f.path for f in list_files(self.root, ["specs/a.md"]).files], ["specs/a.md"])

    def test_folders_of_lists_every_parent_before_its_children(self) -> None:
        self.assertEqual(folders_of(["a/b/c.md", "a/d.md", "e.md", "f/g.md"]), ["a", "f", "a/b"])


class BindingTest(unittest.TestCase):
    def test_binding_is_found_from_a_sub_folder_and_state_round_trips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binding = write_binding(root, "sample-project")
            binding.remember("knowledge/flow.md", 2, "ab" * 32)
            binding.save_state()
            (root / "knowledge").mkdir()
            found = find_binding(root / "knowledge")
            assert found is not None
            self.assertEqual(found.project, "sample-project")
            self.assertEqual(found.synced("knowledge/flow.md"), (2, "ab" * 32))
            self.assertEqual(found.synced("other.md"), (None, None))

    def test_corrupt_state_is_an_error_not_an_empty_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_binding(root, "sample-project")
            (root / ".dev-hub").mkdir()
            (root / ".dev-hub" / "state.json").write_text("{broken", encoding="utf-8")
            with self.assertRaises(CliError):
                load_binding(root)


    def test_the_state_of_another_project_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binding = write_binding(root, "one")
            binding.remember("a.md", 2, "ab" * 32)
            binding.save_state()
            self.assertEqual(load_binding(root).synced("a.md")[0], 2)
            self.assertEqual(write_binding(root, "two").synced("a.md"), (None, None))

    def test_a_state_of_an_older_plugin_without_the_project_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_binding(root, "one")
            (root / ".dev-hub").mkdir()
            (root / ".dev-hub" / "state.json").write_text('{"files": {"a.md": {"version": 4, "sha256": "x"}}}', encoding="utf-8")
            self.assertEqual(load_binding(root).synced("a.md"), (4, "x"))


class PlanTest(unittest.TestCase):
    def test_plan_marks_add_update_unchanged_and_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in {"same.md": b"same", "new.md": b"new", "mine.md": b"v2 here", "theirs.md": b"mine"}.items():
                (root / name).write_bytes(content)
            binding = write_binding(root, "p")
            binding.remember("mine.md", 1, "old")
            binding.remember("theirs.md", 1, "old")
            local = list_files(root).files
            remote = {
                "same.md": {"version": 3, "sha256": sha256_of(root / "same.md")},
                "mine.md": {"version": 1, "sha256": "f" * 64},
                "theirs.md": {"version": 2, "sha256": "e" * 64},
            }
            plan = plan_local(binding, local, remote)
            actions = {i["path"]: (i["action"], i["base_version"]) for i in plan["items"]}
            self.assertEqual(actions, {"same.md": ("unchanged", 3), "new.md": ("add", None),
                                       "mine.md": ("update", 1), "theirs.md": ("stale", 1)})
            self.assertEqual(plan["summary"], {"add": 1, "update": 1, "unchanged": 1, "stale": 1, "removed": 0, "outdated": 0})


class EnvTest(unittest.TestCase):
    def test_env_pairs_parse_and_bad_pairs_fail(self) -> None:
        self.assertEqual(parse_env(["device=W30", "os = Windows 11"]), {"device": "W30", "os": "Windows 11"})
        with self.assertRaises(CliError):
            parse_env(["device"])


if __name__ == "__main__":
    unittest.main()

