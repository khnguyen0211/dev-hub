"""The shards hold every test file once, balance the work and report the failures of every shard."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from checks.integration_shards import run_sharded, split, weight


class ShardsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "tests" / "integration"
        self.folder.mkdir(parents=True)
        for n in range(7):
            (self.folder / f"test_{n}.py").write_text("async def test_a() -> None: ...\n" * (n + 1), encoding="utf-8")
        (self.folder / "deeper").mkdir()
        (self.folder / "deeper" / "test_7.py").write_text("def test_a(): ...\n", encoding="utf-8")
        (self.folder / "helpers.py").write_text("def test_not_a_test_file(): ...\n", encoding="utf-8")

    def test_every_file_is_in_exactly_one_shard(self):
        files = sorted(self.folder.rglob("test_*.py"))
        groups = split(files, 3)
        self.assertEqual(sorted(f for g in groups for f in g), files)
        loads = [sum(weight(f) for f in g) for g in groups]
        self.assertLessEqual(max(loads) - min(loads), 3)

    def test_fewer_files_than_shards_gives_no_empty_shard(self):
        self.assertEqual(len(split(sorted(self.folder.glob("test_*.py"))[:2], 4)), 2)

    def test_each_shard_has_its_own_database_and_every_failure_is_reported(self):
        seen: dict[str, list[str]] = {}

        def run(paths, env):
            seen[env["DEVHUB_TEST_DATABASE_URL"]] = paths
            return [f"failed {p}" for p in paths if p.endswith(("test_0.py", "test_6.py"))]

        problems = run_sharded(run, self.folder, 3)
        self.assertEqual(len(seen), 3)
        self.assertEqual(sorted(p for paths in seen.values() for p in paths),
                         ["tests/integration/deeper/test_7.py", *(f"tests/integration/test_{n}.py" for n in range(7))])
        self.assertEqual(sorted(problems), ["failed tests/integration/test_0.py", "failed tests/integration/test_6.py"])

    def test_an_empty_folder_is_a_problem_not_a_pass(self):
        empty = self.folder / "none"
        empty.mkdir()
        self.assertEqual(len(run_sharded(lambda *_: [], empty)), 1)


if __name__ == "__main__":
    unittest.main()
