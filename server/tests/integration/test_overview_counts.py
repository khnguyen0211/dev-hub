"""Counts are counts, not the length of a page, and one project's answer does not read the others (plan 009 I14)."""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select

from app.modules.builds.models import Build
from app.modules.projects.models import Project
from tests.integration.conftest import Hub
from tests.integration.helpers import P, standard_project
from tests.integration.statement_support import statements
from tests.integration.test_mcp import call, mcp_client


async def _add_builds(app: Any, count: int) -> None:
    """Straight into the table: 205 uploads would test the upload, slowly."""
    at = datetime(2026, 1, 1, tzinfo=UTC)
    async with app.state.ctx.db.sessions() as session:
        project = await session.scalar(select(Project))
        session.add_all(
            Build(
                project_id=project.id,
                version=f"1.0.{n}",
                revision_number=0,
                actor_label="An Tran @ dev-pc",
                client_key=f"build-{n:04}",
                created_at=at + timedelta(minutes=n),
            )
            for n in range(count)
        )
        await session.commit()


async def test_205_builds_are_205_everywhere(app: Any, hub: Hub) -> None:
    an, _, _, token, _ = await standard_project(hub)
    await _add_builds(app, 205)
    overview = (await an.get(f"{P}/overview")).json()
    assert (overview["build_count"], overview["newest_build"]) == (205, "1.0.204")
    assert [b["version"] for b in overview["lineage"]["builds"]] == [f"1.0.{n}" for n in range(185, 205)]
    (listed,) = (await an.get("/api/v1/projects")).json()
    assert (listed["build_count"], listed["newest_build"]) == (205, "1.0.204")
    async with mcp_client(hub, token) as client:
        (project,) = (await call(client, "list_projects"))["result"]
        assert (project["build_count"], project["newest_build"]) == (205, "1.0.204")
        assert (await call(client, "get_project", project="sample-project"))["newest_build"] == "1.0.204"


async def test_get_project_reads_only_its_own_project(app: Any, hub: Hub) -> None:
    _, dev, _, token, _ = await standard_project(hub)
    async with mcp_client(hub, token) as client:
        await call(client, "get_project", project="sample-project")  # the first one notes that the device was seen
        with statements(app) as one:
            await call(client, "get_project", project="sample-project")
        for n in range(3):
            assert (await dev.post("/api/v1/projects", json={"name": f"other-{n}"})).status_code == 201
        with statements(app) as four:
            await call(client, "get_project", project="sample-project")
    assert len(one) == len(four) > 0
