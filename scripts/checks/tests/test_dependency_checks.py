"""Tests of the dependency checks (plan 003 A3, A4, A6): each rule fails on a violating tree and passes on a clean one."""

import tempfile
import unittest
from pathlib import Path

from checks import dependency_checks as dc


def _tree(files: dict[str, str]) -> Path:
    root = Path(tempfile.mkdtemp())
    for rel, source in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return root


class ModuleEdgesTest(unittest.TestCase):
    def test_listed_edge_passes(self) -> None:
        root = _tree({"server/app/modules/files/service.py": "from app.modules.projects.service import ProjectsService\n"})
        self.assertEqual(dc.check_dependencies(root), [])

    def test_unlisted_edge_fails(self) -> None:
        root = _tree({"server/app/modules/activity/service.py": "from app.modules.runs.service import RunsService\n"})
        self.assertIn("edge activity → runs", " ".join(dc.check_dependencies(root)))

    def test_records_has_no_edges_and_builds_runs_may_use_it(self) -> None:
        root = _tree({"server/app/modules/runs/service.py": "from app.modules.records.intake import RecordIntake\n",
                      "server/app/modules/builds/service.py": "from app.modules.records.domain import RECORD_RULES\n"})
        self.assertEqual(dc.check_dependencies(root), [])
        root = _tree({"server/app/modules/records/intake.py": "from app.modules.runs.service import RunsService\n"})
        self.assertIn("edge records → runs", " ".join(dc.check_dependencies(root)))

    def test_projects_never_imports_files(self) -> None:
        root = _tree({"server/app/modules/projects/folders_service.py": "from app.modules.files.service import X\n"})
        self.assertIn("edge projects → files", " ".join(dc.check_dependencies(root)))

    def test_cycle_is_found(self) -> None:
        # The tree before plan 003 T2: users (then `identity`) imported projects' domain while projects imported users.
        self.assertEqual(dc.find_cycles({"users": {"projects"}, "projects": {"users"}}),
                         [["projects", "users", "projects"]])

    def test_hidden_edge_through_another_service_fails(self) -> None:
        source = "class S:\n    async def f(self):\n        return await self.projects.users.users_by_ids()\n"
        self.assertIn("self.projects.users", " ".join(dc.check_attribute_chains("server/app/modules/runs/service.py", source)))

    def test_own_attribute_passes(self) -> None:
        source = "class S:\n    async def f(self):\n        return await self.users.users_by_ids()\n"
        self.assertEqual(dc.check_attribute_chains("server/app/modules/runs/service.py", source), [])


class UnitOfWorkTest(unittest.TestCase):
    def test_composable_method_that_commits_fails(self) -> None:
        source = ('class S:\n    async def add(self):\n        """In the caller\'s transaction: adds a row."""\n'
                  "        await self.session.commit()\n")
        self.assertIn("calls commit()", " ".join(dc.check_unit_of_work("server/app/modules/x/service.py", source)))

    def test_composable_method_with_write_or_conflict_fails(self) -> None:
        source = ('async def add(session):\n    """In the caller\'s transaction."""\n'
                  "    await write_or_conflict(session, None, 'x')\n")
        self.assertTrue(dc.check_unit_of_work("server/app/modules/x/service.py", source))

    def test_releasing_a_savepoint_passes(self) -> None:
        source = ('async def add(session):\n    """In the caller\'s transaction."""\n'
                  "    savepoint = await session.begin_nested()\n    await savepoint.commit()\n")
        self.assertEqual(dc.check_unit_of_work("server/app/infra/db.py", source), [])

    def test_use_case_may_commit(self) -> None:
        source = 'async def create(self):\n    """Creates a project."""\n    await self.session.commit()\n'
        self.assertEqual(dc.check_unit_of_work("server/app/modules/x/service.py", source), [])


class TaskCreationTest(unittest.TestCase):
    def test_task_outside_the_supervisor_fails(self) -> None:
        source = "import asyncio\nasyncio.create_task(f())\n"
        self.assertTrue(dc.check_task_creation("server/app/modules/storage/background.py", source))
        self.assertEqual(dc.check_task_creation(dc.TASK_OWNER, source), [])


if __name__ == "__main__":
    unittest.main()
