"""Tests of plan conformance: a ticked task's missing file fails unless the change is written down."""

import tempfile
import unittest
from pathlib import Path

from checks import plan_checks as pc

TASKS = """# Tasks

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Routes | `server/app/routes/{runs,builds}.py` | D2 | test | [x] | ok |
| T2 | Later | `server/app/later.py` | D2 | test | [ ] | |
| T3 | Web | `web/**` (`src/main.tsx`) | D2 | test | [x] | ok |

## 3. Decided during implementation
{decided}
"""


def make_plan(root: Path, decided: str = "", changed: str = "") -> Path:
    plan = root / "plans" / "009-x"
    plan.mkdir(parents=True)
    (plan / "tasks.md").write_text(TASKS.replace("{decided}", decided), encoding="utf-8")
    (plan / "tech-design.md").write_text(f"# Design\n{changed}\n", encoding="utf-8")
    (root / "server" / "app" / "routes").mkdir(parents=True)
    (root / "server" / "app" / "routes" / "runs.py").write_text("", encoding="utf-8")
    (root / "web" / "src").mkdir(parents=True)
    (root / "web" / "src" / "main.tsx").write_text("", encoding="utf-8")
    return plan


class PlanFilesTest(unittest.TestCase):
    def test_expand_braces(self) -> None:
        self.assertEqual(pc.expand("a/{b,c}.py"), ["a/b.py", "a/c.py"])

    def test_missing_file_of_a_ticked_task_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp))
            problems = pc.check_plan_files(Path(tmp), plan, "In progress")
            self.assertEqual(len(problems), 1)
            self.assertIn("T1: `server/app/routes/builds.py` does not exist", problems[0])

    def test_recorded_change_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp), decided="| builds and runs share `server/app/routes/builds.py`… |")
            self.assertEqual(pc.check_plan_files(Path(tmp), plan, "Done"), [])
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp), changed="Changed: routes are grouped by family,\nso there is no `builds.py`.\n")
            self.assertEqual(pc.check_plan_files(Path(tmp), plan, "Done"), [])

    def test_a_file_marked_deleted_must_be_gone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = make_plan(root, decided="| `server/app/routes/builds.py` merged |")
            rows = "| T4 | Drop | `server/app/old.py` (deleted), `server/app/routes/runs.py` (deleted) | D2 | test | [x] | ok |\n"
            tasks = plan / "tasks.md"
            tasks.write_text(tasks.read_text(encoding="utf-8").replace("\n## 3.", rows + "\n## 3."), encoding="utf-8")
            problems = pc.check_plan_files(root, plan, "Done")
            self.assertEqual(len(problems), 1, problems)  # old.py is gone as planned; runs.py is still there
            self.assertIn("T4: `server/app/routes/runs.py` is marked deleted but still exists", problems[0])

    def test_a_mention_inside_another_name_does_not_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp), decided="| tools go to `tools_builds.py` |")
            self.assertEqual(len(pc.check_plan_files(Path(tmp), plan, "Done")), 1)

    def test_upper_case_tick_is_checked_and_section_4_does_not_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp))
            tasks = (plan / "tasks.md").read_text(encoding="utf-8").replace("| [x] | ok |\n| T2", "| [X] | ok |\n| T2")
            tasks += "\n## 4. For a later plan\n`server/app/routes/builds.py` later\n"
            (plan / "tasks.md").write_text(tasks, encoding="utf-8")
            self.assertEqual(len(pc.check_plan_files(Path(tmp), plan, "Done")), 1)

    def test_malformed_task_row_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp))
            (plan / "tasks.md").write_text("| T1 | short row | [x] |\n", encoding="utf-8")
            self.assertIn("7 columns", pc.check_plan_files(Path(tmp), plan, "Done")[0])

    def test_plans_not_started_are_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = make_plan(Path(tmp))
            self.assertEqual(pc.check_plan_files(Path(tmp), plan, "Approved"), [])



class TestFileTest(unittest.TestCase):
    def test_every_usual_place_of_a_test_counts_and_a_name_that_only_sounds_like_it_does_not(self):
        for path in ("server/tests/a.py", "src/test_a.py", "web/a.test.ts", "a_test.go", "src/ATest.java", "src/Shop.Tests/CapShould.cs",
                     "Tests/Unit/Cap.cs", "Shop.IntegrationTests/Cap.cs", "src/ShopTests/CapCases.swift"):
            self.assertTrue(pc.TEST_FILE.search(path), path)
        for path in ("app/latest.py", "app/Contests.cs", "contests/a.py", "app/inspect.py"):
            self.assertFalse(pc.TEST_FILE.search(path), path)


if __name__ == "__main__":
    unittest.main()
