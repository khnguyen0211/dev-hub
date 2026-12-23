"""The registers keep what is known in sight: open points, reviews and the promises of a plan."""

import json
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from checks import ledger_checks as lc
from checks import plan_checks as pc

CONFIG = {
    "git": {"work_branch": "develop", "release_branch": "main"},
    "code": {"max_lines": 300, "suffixes": [".py", ".ts"], "config_suffixes": [], "folders": ["server/"], "skip_folders": [], "generated": []},
    "guard": {"ask_commands": []}, "lanes": {}, "promises_from_plan": 10, "open_points_from_journal": "2026-12-23",
    "risky": {"data": ["server/migrations/", "server/app/*/models.py"], "gate": [".claude/harness.json"]},
}
POINTS = "Next number: OP-9\n\n| # | Since | What | If | Due |\n|---|---|---|---|---|\n"
REVIEWS = "| Date | Reached | Kind | By | Found |\n|---|---|---|---|---|\n"
PROMISES = "# D\n\n## D12. Promises and their proof\n\n| Promise | What | Proof |\n|---|---|---|\n"


class Repo(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write(".claude/harness.json", json.dumps(CONFIG))

    def write(self, path: str, text: str) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def git(self, *args: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", *identity, *args], cwd=self.root, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, path: str, text: str = "x") -> str:
        self.write(path, text)
        self.git("add", "-A")
        self.git("commit", "-qm", f"change {path}")
        return self.git("rev-parse", "--short", "HEAD")


class OpenPointsTest(Repo):
    def points(self, *rows: str) -> list[str]:
        self.write("docs/open-points.md", POINTS + "".join(f"| {row} |\n" for row in rows))
        return lc.check_open_points(self.root)

    def test_good_rows_pass(self) -> None:
        self.assertEqual(self.points("OP-1 | d | a | b | release", "OP-2 | d | a | b | 2027-01-31", "OP-3 | d | a | b | accepted",
                                     "OP-4 | d | a | b | owner 2027-01-15"), [])

    def test_bad_rows_are_named(self) -> None:
        for row in ("OP-1 | d | a | b | soon", "OP-1 | d | a | b | owner", "OP-1 | d | a | b | 2026-13-45", "OP-1 | d | a | | release",
                    "**OP-1** | d | a | b | release", "OP-9 | d | a | b | release"):
            self.assertEqual(len(self.points(row)), 1, row)
        self.assertEqual(len(self.points("OP-3 | d | a | b | release", "OP-3 | d | c | e | release")), 1)

    def test_without_the_next_number_an_old_one_could_come_back(self) -> None:
        self.write("docs/open-points.md", POINTS.replace("Next number: OP-9", ""))
        self.assertEqual(len(lc.check_open_points(self.root)), 1)

    def test_a_row_with_too_few_cells_is_named_and_breaks_nothing(self) -> None:
        self.assertEqual(len(self.points("OP-1 | d | release", "OP-2 | d | a | b | release")), 1)
        self.assertEqual(len(lc.due_now(self.root, date(2027, 1, 1))), 1)
        self.assertEqual(lc.for_the_owner(self.root), [])

    def test_what_a_new_journal_did_not_verify_names_a_point_or_none(self) -> None:
        self.points()
        good = ("- Not verified: a phone (OP-4); a Mac (OP-5).\n", "- **Not verified:** none\n", "- Not verified: `none`.\n")
        bad = ("- Not verified: a phone.\n", "- Not verified: a phone (OP-4); also a Mac, never tried.\n", "- Not verified: OP-99.\n", "- Not verified: a phone (OP-9).\n",
               "- Not verified: none of the CLI paths ran on a Mac.\n")
        self.write("docs/journal/2026-12-01-0000-old.md", bad[0])
        for text, count in [(t, 0) for t in good] + [(t, 1) for t in bad]:
            self.write("docs/journal/2026-12-24-0000-a.md", text)
            self.assertEqual(len(lc.check_open_points(self.root)), count, text)

    def test_release_and_a_passed_date_are_due(self) -> None:
        self.points("OP-1 | d | a | b | release", "OP-2 | d | a | b | 2027-01-31", "OP-3 | d | a | b | owner 2027-01-31",
                    "OP-4 | d | a | b | accepted")
        self.assertEqual(len(lc.due_now(self.root, date(2027, 1, 30))), 1)
        self.assertEqual(len(lc.due_now(self.root, date(2027, 1, 31))), 3)
        self.assertEqual(len(lc.for_the_owner(self.root)), 1)


class ReviewTest(Repo):
    def setUp(self) -> None:
        super().setUp()
        self.git("init", "-qb", "develop")
        self.write("server/migrations/versions/0001.py", "x")
        self.write("docs/open-points.md", POINTS)
        self.first = self.commit("server/app/runs/models.py")

    def reviewed(self, *rows: str) -> None:
        whole = f"| 2026-12-23 | `{self.first}` | whole | r | nothing |\n"
        self.write("docs/reviews.md", REVIEWS + whole + "".join(f"| 2026-12-24 | {row} | r | nothing |\n" for row in rows))

    def test_a_risky_commit_needs_a_row_that_covers_it(self) -> None:
        self.reviewed()
        a = self.commit("docs/a.md")
        self.assertEqual(lc.unreviewed(self.root), [])
        b = self.commit("server/migrations/versions/0007.py")
        c = self.commit("server/app/runs/models.py", "y")
        self.assertEqual(len(lc.unreviewed(self.root)), 2)
        self.reviewed(f"`{b}..{c}` | waived")  # a later row never clears an earlier commit
        self.assertEqual(len(lc.unreviewed(self.root)), 1)
        self.reviewed(f"`{b}..{c}` | waived", f"`{a}..{b}` | change")
        self.assertEqual(lc.unreviewed(self.root), [])

    def test_what_cannot_be_known_is_not_a_pass(self) -> None:
        self.assertEqual(len(lc.unreviewed(self.root)), 1)  # no register
        self.reviewed("`abcdef1..abcdef2` | change")
        self.assertIn("does not exist", lc.unreviewed(self.root)[0])
        self.first = "abcdef1"
        self.reviewed()
        self.assertIn("not in the history", lc.unreviewed(self.root)[0])

    def test_a_risky_path_that_moved_or_left_the_list_still_counts_for_the_commits_before(self) -> None:
        self.reviewed()
        changed = self.commit("server/migrations/versions/0009.py")
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": ["backend/"]}}))
        self.git("mv", "server/migrations", "backend")
        self.commit("docs/a.md")
        self.assertEqual([line.split()[0] for line in lc.unreviewed(self.root)][-1], changed)
        self.commit(".claude/harness.json", "broken in between")
        self.commit(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": ["backend/"]}}))
        self.assertIn(changed, [line.split()[0] for line in lc.unreviewed(self.root)])

    def test_a_row_says_what_it_covers_in_the_way_of_its_kind(self) -> None:
        self.reviewed("`plans/010-x` | design", "`abcdef1..abcdef2` | waived")
        self.assertEqual(lc.check_reviews(self.root), [])
        self.reviewed("`abcdef1` | change", "`abcdef1..abcdef2` | looked at", "`abcdef1` | design")
        self.assertEqual(len(lc.check_reviews(self.root)), 3)

    def test_a_risky_path_that_matches_nothing_is_a_hole(self) -> None:
        self.assertEqual(lc.check_risky_paths(self.root), [])
        self.write("server/new.py", "not committed yet")
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": ["server/new.py"]}}))
        self.assertEqual(lc.check_risky_paths(self.root), [])
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": ["server/migration/"]}}))
        self.assertEqual(len(lc.check_risky_paths(self.root)), 1)
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {}}))
        self.assertEqual(len(lc.check_risky_paths(self.root)), 1)

    def test_only_the_last_whole_review_is_the_start(self) -> None:
        self.reviewed()
        later = self.commit("server/migrations/versions/0009.py")
        self.assertEqual(len(lc.unreviewed(self.root)), 1)
        self.first = "abcdef1"  # of an earlier history
        self.reviewed(f"`{later}` | whole")
        self.assertEqual(lc.unreviewed(self.root), [])

    def test_a_design_row_covers_no_commit(self) -> None:
        self.commit("server/migrations/versions/0009.py")
        self.reviewed("`plans/010-x` | design")
        self.assertEqual(len(lc.unreviewed(self.root)), 1)

    def test_a_git_log_that_fails_is_not_a_pass(self) -> None:
        self.reviewed()
        self.write(".claude/harness.json", json.dumps({**CONFIG, "risky": {"data": [":(nonsense)x"]}}))
        with mock.patch.object(lc, "_pathspec", lambda path: path):
            self.assertIn("git log failed", lc.unreviewed(self.root)[0])

    def test_the_number_of_a_closed_point_never_comes_back(self) -> None:
        def points(following: int, *numbers: int) -> list[str]:
            head = POINTS.replace("OP-9", f"OP-{following}")  # the commit of setUp holds OP-9
            self.write("docs/open-points.md", head + "".join(f"| OP-{n} | d | a | b | release |\n" for n in numbers))
            return lc.check_open_points(self.root)

        self.assertEqual(points(13, 10, 12), [])
        self.git("add", "-A")
        self.git("commit", "-qm", "points")
        self.assertEqual(points(14, 10, 13), [])  # 12 closed, 13 is new
        self.assertEqual(len(points(14, 10, 11, 13)), 1)  # 11 was given out and closed before
        self.assertEqual(len(points(12, 10)), 1)  # the counter went back


class PromisesTest(Repo):
    def promises(self, name: str, rows: str, status: str) -> list[str]:
        self.write(f"plans/{name}/tech-design.md", PROMISES + rows)
        return pc.check_promises(self.root, self.root / "plans" / name, status)

    def test_a_new_plan_needs_the_table_an_old_one_and_a_draft_do_not(self) -> None:
        self.assertEqual(self.promises("009-x", "", "Approved"), [])
        self.assertEqual(self.promises("010-x", "", "Draft"), [])
        self.assertEqual(self.promises("010-x", "", "Dropped"), [])
        self.assertEqual(len(self.promises("010-x", "", "Waiting for approval")), 1)
        self.assertEqual(self.promises("010-x", "\nNone: only texts change.\n", "Waiting for approval"), [])

    def test_none_does_not_excuse_rows_that_stand_there(self) -> None:
        self.assertEqual(len(self.promises("010-x", "| capped | words | |\n\nNone: only texts change.\n", "Approved")), 1)

    def test_each_promise_has_a_proof_and_at_the_end_the_test_exists(self) -> None:
        row = "| `/api/v1/x` is capped at 1 MB | many words | `server/tests/test_cap.py::test_cap` on `/api/v1/x` |\n"
        self.assertEqual(self.promises("010-x", row, "Approved"), [])
        self.assertEqual(len(self.promises("010-x", "| capped | words | |\n", "Approved")), 1)
        self.assertEqual(len(self.promises("010-x", row, "Waiting for owner check")), 1)
        self.write("server/tests/test_cap.py", "def test_other(): ...")
        self.assertEqual(len(self.promises("010-x", row, "Waiting for owner check")), 1)
        self.write("server/tests/test_cap.py", "def test_cap(): ...")
        self.assertEqual(self.promises("010-x", row, "Waiting for owner check"), [])
        self.assertEqual(self.promises("010-x", row, "Done"), [])

    def test_what_counts_as_a_proof(self) -> None:
        self.write("server/app/cap.py", "def cap(): ...")
        self.write("web/src/cap.test.ts", 'it("stops at the limit", () => {});')
        self.write("docs/measured.md", "| 1 MB of words | 12 ms |")
        self.write("server/tests/test_cap.py", "def test_cap_twice(): ...\n# TODO test_gone is missing\n")
        self.write("server/app/latest.py", "LIMIT = 1")
        for proof, good in (("`web/src/cap.test.ts::stops at the limit`", True), ("`docs/measured.md::1 MB of words`", True),
                            ("`docs/measured.md`", False), ("`server/app/latest.py::LIMIT`", False), ("`server/tests/test_cap.py::test_gone`", False),
                            ("`server/app/cap.py::cap`", False), ("tried by hand", False),
                            ("`server/tests/test_cap.py::test_cap`", False), ("`web/src/cap.test.ts::stops at the limit`, `a.md::b`", False)):
            found = self.promises("010-x", f"| capped | words | {proof} |\n", "Done")
            self.assertEqual(found == [], good, proof)


if __name__ == "__main__":
    unittest.main()
