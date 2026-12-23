"""`check.py --changed` leaves a step out only when it is sure: everything else runs."""

import json
import unittest

from checks import changed_paths as cp
from checks.tests.test_ledger_checks import CONFIG, Repo

RULES = {
    "steps": {"unit": ["src/", "shared/cases.json"], "page": ["web/", "shared/"]},
    "no_slow_step": ["docs/", "README.md"],
    "runs_everything": ["src/run.py"],
    "complete_before_release": [{"paths": ["src/data/"], "commands": ["all", "walk"]}, {"paths": ["src/data/", "walks/"], "commands": ["walk", "old data"]}],
}
LABELS = ["form", "unit tests", "page tests"]


class ChangedPathsTest(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.rules(RULES)
        self.git("init", "-qb", "develop")
        for path in ("src/a.py", "web/b.ts", "docs/c.md"):
            self.commit(path)
        self.git("branch", "main")

    def rules(self, rules: dict | None, **config: object) -> None:
        self.write(".claude/harness.json", json.dumps({**CONFIG, **config, **({} if rules is None else {cp.KEY: rules})}))

    def test_what_is_not_released_is_seen_in_every_state(self) -> None:
        self.assertEqual(cp.changed(self.root), [])
        self.commit("src/committed.py")
        self.write("src/staged.py", "x")
        self.git("add", "src/staged.py")
        self.write("web/b.ts", "changed")
        self.write("docs/tên mới.md", "new")
        self.assertEqual(cp.changed(self.root), ["docs/tên mới.md", "src/committed.py", "src/staged.py", "web/b.ts"])

    def test_a_staged_change_that_the_folder_no_longer_shows_is_seen(self) -> None:
        self.write("src/a.py", "staged")
        self.git("add", "src/a.py")
        self.write("src/a.py", "x")
        self.assertEqual(cp.changed(self.root), ["src/a.py"])

    def test_a_moved_and_a_deleted_file_are_seen_where_they_were(self) -> None:
        self.git("mv", "src/a.py", "docs/a.py")
        (self.root / "web/b.ts").unlink()
        self.assertEqual(cp.changed(self.root), ["docs/a.py", "src/a.py", "web/b.ts"])

    def test_only_a_step_whose_paths_did_not_change_is_left_out(self) -> None:
        for paths, out in ((["src/a.py"], {"page tests"}), (["web/b.ts"], {"unit tests"}), (["shared/cases.json"], set()),
                           (["docs/c.md"], {"unit tests", "page tests"}), ([], {"unit tests", "page tests"}), (["src/a.py", "web/b.ts"], set())):
            self.assertIsNone(cp.everything_because(self.root, paths), paths)
            self.assertEqual(cp.left_out(self.root, LABELS, paths), out, paths)

    def test_in_doubt_everything_runs(self) -> None:
        self.assertIn("does not know new/x.py", cp.everything_because(self.root, ["docs/c.md", "new/x.py"]) or "")
        self.assertIn("does not know README.md.bak", cp.everything_because(self.root, ["README.md.bak"]) or "")  # a file entry is one file
        self.assertIn("src/run.py decides", cp.everything_because(self.root, ["docs/c.md", "src/run.py"]) or "")
        self.assertIn("git cannot", cp.everything_because(self.root, None) or "")
        self.rules(None)
        self.assertIn("has no", cp.everything_because(self.root, []) or "")

    def test_without_a_released_branch_git_cannot_say(self) -> None:
        self.git("branch", "-D", "main")
        self.assertIsNone(cp.changed(self.root))
        self.assertEqual(cp.release_needs(self.root, None), ["all", "walk", "old data"])

    def test_what_is_merged_here_and_not_pushed_is_not_released(self) -> None:
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.commit("src/data/2.sql")
        for branch in ("develop", "main"):
            self.git("branch", "-f", "main", "develop") if branch == "develop" else self.git("checkout", "-q", "main")
            self.assertEqual(cp.changed(self.root), ["src/data/2.sql"], branch)

    def test_with_one_branch_the_pushed_commit_is_the_released_one(self) -> None:
        self.rules(RULES, git={"work_branch": "main", "release_branch": "main"})
        self.git("checkout", "-q", "main")
        self.assertIsNone(cp.changed(self.root))
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.commit("src/new.py")
        self.assertIn("src/new.py", cp.changed(self.root) or [])

    def test_the_complete_tests_are_asked_for_where_they_are_named(self) -> None:
        self.assertEqual(cp.release_needs(self.root, ["src/data/1.sql"]), ["all", "walk", "old data"])
        self.assertEqual(cp.release_needs(self.root, ["walks/a.ts"]), ["walk", "old data"])
        self.assertEqual(cp.release_needs(self.root, ["src/a.py"]), [])
        self.rules(None)
        self.assertEqual(cp.release_needs(self.root, None), [])

    def test_an_entry_that_names_nothing_is_an_error(self) -> None:
        self.rules({"steps": {"unit": ["src/", "gone/"], "old": ["web/"]}, "no_slow_step": ["docs", "web/b.ts/"]})
        found = " | ".join(cp.check_tests_by_path(self.root, LABELS))
        for part in ("'old', and no step", "gone/ does not exist", "docs does not exist as a file", "web/b.ts/ does not exist"):
            self.assertIn(part, found)
        self.assertEqual(len(cp.check_tests_by_path(self.root, LABELS)), 4)


if __name__ == "__main__":
    unittest.main()
