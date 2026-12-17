"""Tests of the architecture checks: each rule fails on a violating file and passes on a clean one."""

import tempfile
import unittest
from pathlib import Path

from checks import architecture_checks as ac

CLEAN_SERVICE = """
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.runs.models import Run
from app.modules.runs.repository import RunsRepository
from app.modules.projects.service import ProjectsService

class RunsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = RunsRepository(session)

    async def get(self, number: int) -> Run | None:
        run = await self.repo.by_number(number)
        await self.session.commit()
        return run
"""


class ModuleFileTest(unittest.TestCase):
    def test_clean_service_passes(self) -> None:
        self.assertEqual(ac.check_module_file("server/app/modules/runs/service.py", CLEAN_SERVICE), [])

    def test_statement_import_and_session_calls_fail(self) -> None:
        source = "from sqlalchemy import select\nasync def f(self):\n    await self.session.scalar(select(1))\n"
        problems = ac.check_module_file("server/app/modules/runs/service.py", source)
        self.assertTrue(any("imports sqlalchemy" in p for p in problems))
        self.assertTrue(any("session.scalar()" in p for p in problems))

    def test_building_a_row_outside_the_repository_fails(self) -> None:
        source = "from app.modules.runs.models import Run\ndef f():\n    return Run(name='x')\n"
        self.assertIn("builds a Run row", " ".join(ac.check_module_file("server/app/modules/runs/service.py", source)))

    def test_repository_may_run_statements(self) -> None:
        source = ("from sqlalchemy import select\nfrom app.modules.runs.models import Run\n"
                  "async def f(session):\n    session.add(Run())\n    return await session.scalar(select(Run))\n")
        self.assertEqual(ac.check_module_file("server/app/modules/runs/repository.py", source), [])

    def test_other_modules_tables_are_off_limits(self) -> None:
        source = "from app.modules.projects.models import Project\n"
        problems = ac.check_module_file("server/app/modules/runs/repository.py", source)
        self.assertIn("call the projects service instead", " ".join(problems))

    def test_domain_has_no_io(self) -> None:
        problems = ac.check_module_file("server/app/modules/runs/domain.py", "from app.infra.db import Database\n")
        self.assertIn("the domain has no I/O", " ".join(problems))


class BypassTest(unittest.TestCase):
    """The import and call forms the first version missed (review of 2026-12-17)."""

    def test_package_form_import_of_another_modules_models(self) -> None:
        source = "from app.modules.projects import models\ndef f():\n    return models.Project()\n"
        problems = ac.check_module_file("server/app/modules/runs/service.py", source)
        self.assertIn("imports app.modules.projects.models", " ".join(problems))
        self.assertIn("builds a models.Project row", " ".join(problems))

    def test_relative_import_of_own_models(self) -> None:
        source = "from .models import Run\ndef f():\n    return Run()\n"
        self.assertIn("builds a Run row", " ".join(ac.check_module_file("server/app/modules/runs/service.py", source)))

    def test_session_aliases_and_connection(self) -> None:
        source = (
            "async def f(self):\n"
            "    db = self.session\n    await db.execute(1)\n"
            "    async with self.sessions() as side:\n        side.add(1)\n"
            "    await (await self.session.connection()).execute(1)\n"
        )
        calls = [p.split(" calls ")[1].split("(")[0] for p in ac.check_module_file("server/app/modules/runs/service.py", source)]
        self.assertEqual(sorted(calls), ["session.add", "session.connection", "session.execute", "session.execute"])

    def test_files_in_sub_folders_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "server" / "app" / "modules" / "runs" / "parts"
            sub.mkdir(parents=True)
            (sub / "extra.py").write_text("from sqlalchemy import select\n", encoding="utf-8")
            for name in ("models.py", "repository.py", "service.py"):
                (sub.parent / name).write_text("", encoding="utf-8")
            self.assertEqual(len(ac.check_server(Path(tmp))), 1)

    def test_request_session_is_not_a_database_session(self) -> None:
        source = "def f(request):\n    return request.session.get('x')\n"
        self.assertEqual(ac.check_module_file("server/app/modules/runs/service.py", source), [])

    def test_adapter_may_not_run_the_transaction(self) -> None:
        source = "async def f(services):\n    await services.session.commit()\n"
        self.assertIn("session.commit()", " ".join(ac.check_adapter_file("server/app/api/routes/x.py", source)))


class AdapterTest(unittest.TestCase):
    def test_adapter_with_sqlalchemy_or_repository_fails(self) -> None:
        source = "from sqlalchemy import text\nfrom app.modules.runs.repository import RunsRepository\n"
        problems = ac.check_adapter_file("server/app/api/routes/system.py", source)
        self.assertEqual(len(problems), 2)

    def test_error_mapping_may_import_sqlalchemy_exc(self) -> None:
        self.assertEqual(ac.check_adapter_file("server/app/api/errors.py", "from sqlalchemy.exc import DBAPIError\n"), [])


class ServerTreeTest(unittest.TestCase):
    def test_module_with_tables_needs_a_repository(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            module = Path(tmp) / "server" / "app" / "modules" / "runs"
            module.mkdir(parents=True)
            (module / "models.py").write_text("", encoding="utf-8")
            (module / "service.py").write_text("", encoding="utf-8")
            self.assertEqual(ac.check_server(Path(tmp)), ["server/app/modules/runs/ has tables but no repository.py"])


class WebCountsTest(unittest.TestCase):
    def test_plural_after_a_count_fails_and_countof_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "web" / "src" / "page.tsx"
            page.parent.mkdir(parents=True)
            page.write_text("<b>{n} files</b>\nconst a = `${n} runs`;\n<b>{countOf(n, 'file', 'files')}</b>\n"
                            "<Tree label={x} files={items} />\n",
                            encoding="utf-8")
            problems = ac.check_web_counts(Path(tmp))
            self.assertEqual([p.split(" ")[0] for p in problems], ["web/src/page.tsx:1", "web/src/page.tsx:2"])


if __name__ == "__main__":
    unittest.main()
