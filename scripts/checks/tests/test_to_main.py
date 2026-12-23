"""The way to the release branch: closed while something is left, and what it does when it is open or git refuses."""

import contextlib
import io
import json
import unittest
from datetime import date

import to_main
from checks.tests.test_ledger_checks import CONFIG, POINTS, REVIEWS, Repo

DAY = date(2027, 1, 1)


class ToMainTest(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.git("init", "-qb", "develop")
        self.write("server/migrations/versions/0001.py", "x")
        self.write("docs/open-points.md", POINTS)
        first = self.commit("server/app/runs/models.py")
        self.git("branch", "main")
        self.write("docs/reviews.md", REVIEWS + f"| 2026-12-23 | `{first}` | whole | r | nothing |\n")
        self.commit("docs/a.md")

    def run_main(self, *arguments: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = to_main.main(list(arguments), self.root)
        return code, out.getvalue()

    def head(self, name: str) -> str:
        return self.git("rev-parse", name)

    def test_ready_merges_and_stays_on_the_release_branch(self) -> None:
        code, out = self.run_main()
        self.assertEqual((code, self.git("branch", "--show-current")), (0, "main"), out)
        self.assertEqual(self.head("main"), self.head("develop"))
        self.assertIn("The owner pushes", out)

    def test_look_changes_nothing(self) -> None:
        before = self.head("main")
        self.assertEqual(self.run_main("--look"), (0, "READY\n"))
        self.assertEqual((self.head("main"), self.git("branch", "--show-current")), (before, "develop"))
        self.write("docs/b.md", "x")
        code, out = self.run_main("--look")
        self.assertEqual(code, 1)
        self.assertIn("NOT READY", out)

    def test_it_refuses_and_merges_nothing_while_something_is_left(self) -> None:
        self.commit("server/migrations/versions/0008.py")
        self.write("docs/open-points.md", POINTS.replace("OP-9", "OP-11") + "| OP-9 | d | a | b | release |\n"
                   "| OP-10 | d | a | b | owner 2099-01-01 |\n")
        self.assertEqual([item.split(" (")[0].split(":")[0] for item in to_main.obstacles(self.root, DAY)],
                         ["the working tree is not clean", "not reviewed", "open points due"])
        before = self.head("main")
        code, out = self.run_main()
        self.assertEqual((code, self.head("main")), (1, before))
        self.assertIn("Waits for the owner (name them in the report):\n      OP-10", out)

    def test_a_change_that_is_hard_to_take_back_waits_until_its_tests_are_said_to_be_green(self) -> None:
        rules = {"steps": {}, "no_slow_step": ["docs/"], "complete_before_release": [{"paths": ["data/"], "commands": ["make all-tests"]}]}
        self.write(".claude/harness.json", json.dumps({**CONFIG, "tests_by_path": rules}))
        base, last = self.git("rev-parse", "--short", "HEAD"), self.commit("docs/b.md")
        self.write("docs/reviews.md", (self.root / "docs/reviews.md").read_text(encoding="utf-8") + f"| 2026-12-24 | `{base}..{last}` | change | r | nothing |\n")
        self.commit("docs/c.md")
        self.assertNotIn("make all-tests", self.run_main("--look")[1])
        self.commit("data/0002.sql")
        before = self.head("main")
        code, out = self.run_main()
        self.assertEqual((code, self.head("main")), (1, before))
        self.assertIn("make all-tests", out)
        code, out = self.run_main("--tested")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.head("main"), self.head("develop"))

    def test_another_branch_is_refused_whatever_its_name(self) -> None:
        self.git("checkout", "-qb", "docs/x")
        self.assertEqual(to_main.obstacles(self.root, DAY), ["the branch is 'docs/x', not develop"])
        self.git("checkout", "-q", "main")
        self.assertEqual(self.run_main()[0], 1)

    def test_a_release_branch_with_its_own_commit_is_not_ready(self) -> None:
        self.git("checkout", "-q", "main")
        self.commit("docs/own.md")
        self.git("checkout", "-q", "develop")
        self.assertIn("main has commits that develop does not have", to_main.obstacles(self.root, DAY)[0])
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("branch", "-qf", "main", "develop~1")
        self.assertIn("origin/main has commits", to_main.obstacles(self.root, DAY)[0])
        self.git("branch", "-qD", "main")
        self.assertIn("there is no branch main", to_main.obstacles(self.root, DAY)[0])

    def test_when_git_refuses_the_work_branch_is_out_again(self) -> None:
        self.git("checkout", "-q", "main")
        self.commit("docs/own.md")
        self.git("checkout", "-q", "develop")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(to_main.merge(self.root), 1)
        self.assertEqual(self.git("branch", "--show-current"), "develop")

    def test_a_broken_register_is_named_and_nothing_else_is_said(self) -> None:
        self.write("docs/open-points.md", POINTS + "| OP-1 | short |\n")
        code, out = self.run_main("--look")
        self.assertEqual(code, 1)
        self.assertIn("OP-1: needs the 5 columns", out)

    def test_every_register_and_the_risky_paths_are_asked(self) -> None:
        self.write("docs/reviews.md", REVIEWS + "| 2026-12-23 | everything | whole | r | nothing |\n")
        self.assertIn("docs/reviews.md 2026-12-23: covers", self.run_main("--look")[1])
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": ["gone/"]}}))
        self.assertIn("gone/ matches no file", self.run_main("--look")[1])

    def test_a_number_reused_since_the_release_is_refused(self) -> None:
        self.write("docs/open-points.md", POINTS + "| OP-3 | d | a | b | accepted |\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "without the check")
        self.assertIn("OP-3: the number belonged to a closed point", to_main.obstacles(self.root, DAY)[0])

    def test_one_branch_for_both_is_asked_and_not_merged(self) -> None:
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "develop")
        now = self.commit(".claude/harness.json", json.dumps({**CONFIG, "git": {"work_branch": "main", "release_branch": "main"}, "risky": {
            "data": ["server/migrations/"]}}))
        self.assertIn("not reviewed", self.run_main()[1])  # taking the gate out of its own list is a change to the gate
        self.commit("docs/reviews.md", REVIEWS + f"| 2026-12-24 | `{now}` | whole | r | nothing |\n")
        code, out = self.run_main()
        self.assertEqual((code, out), (0, "main is ready. The owner pushes.\n"))

    def test_without_a_configuration_nothing_is_ready(self) -> None:
        self.write(".claude/harness.json", "{}")
        self.assertTrue(to_main.obstacles(self.root, DAY))


if __name__ == "__main__":
    unittest.main()
