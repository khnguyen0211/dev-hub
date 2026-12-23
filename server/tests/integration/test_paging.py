"""Older builds and revisions are reached with `before` (plan 009 D4.1): none lost, none twice."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import select

from app.modules.builds.models import Build
from app.modules.projects.models import Project
from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project

START = datetime(2026, 1, 1, tzinfo=UTC)


async def _builds_at(app: Any, minutes: list[int]) -> None:
    """Build `1.0.<n>` of minute `minutes[n]`; equal minutes are builds of one instant."""
    async with app.state.ctx.db.sessions() as session:
        project = await session.scalar(select(Project).where(Project.name == "sample-project"))
        session.add_all(
            Build(
                project_id=project.id,
                version=f"1.0.{n}",
                revision_number=0,
                actor_label="An Tran @ dev-pc",
                client_key=f"build-{n:04}",
                created_at=START + timedelta(minutes=minute),
            )
            for n, minute in enumerate(minutes)
        )
        await session.commit()


async def _all_pages(client: httpx.AsyncClient, path: str, field: str, limit: int) -> list[Any]:
    found: list[Any] = []
    query: dict[str, Any] = {"limit": limit}
    for _ in range(20):
        page = (await client.get(path, params=query)).json()
        found += [row[field] for row in page]
        if len(page) < limit:
            return found
        query["before"] = found[-1]
    raise AssertionError(f"no last page: {found}")


async def test_builds_of_one_instant_are_neither_lost_nor_doubled(app: Any, hub: Hub) -> None:
    an, *_ = await standard_project(hub)
    await _builds_at(app, [0, 1, 1, 1, 1, 2, 3])
    whole = [b["version"] for b in (await an.get(f"{P}/builds")).json()]
    assert (whole[:2], whole[-1], len(whole)) == (["1.0.6", "1.0.5"], "1.0.0", 7)
    for limit in (1, 2, 3, 7):  # 7: the page after a full last page is empty
        assert await _all_pages(an, f"{P}/builds", "version", limit) == whole, limit


async def test_revisions_before_a_number(hub: Hub) -> None:
    an, dev, *_ = await standard_project(hub)
    for n in range(5):
        assert (await push(dev, {f"bench-notes/{n}.md": (b"x", None)})).status_code == 200
    assert await _all_pages(an, f"{P}/revisions", "number", 2) == [5, 4, 3, 2, 1]
    assert (await an.get(f"{P}/revisions", params={"before": 1})).json() == []
    assert (await an.get(f"{P}/revisions", params={"before": 0})).status_code == 422


async def test_a_cursor_leads_to_the_next_page_of_each_list(hub: Hub) -> None:
    an, dev, *_ = await standard_project(hub)
    for n in range(5):
        assert (await push(dev, {f"bench-notes/{n}.md": (b"x", None)})).status_code == 200
        assert (await push_run(dev, f"run-{n}", None, {"a.log": b"ok"})).status_code == 201
    for path, rows, field in (("tree", "files", "path"), ("runs", "runs", "number"), ("activity", "entries", "id")):
        whole = [row[field] for row in (await an.get(f"{P}/{path}")).json()[rows]]
        assert len(whole) >= 5, path
        found: list[Any] = []
        cursor: str | None = None
        for _ in range(len(whole)):  # two on a page: more than enough, and an end when a page repeats
            query = {"limit": 2, **({"cursor": cursor} if cursor else {})}
            page = (await an.get(f"{P}/{path}", params=query)).json()
            found += [row[field] for row in page[rows]]
            cursor = page["next_cursor"]
            if cursor is None:
                break
        assert found == whole, path


async def test_a_point_that_does_not_exist_or_is_given_twice(hub: Hub) -> None:
    an, dev, *_ = await standard_project(hub)
    assert (await publish(dev, "1.0.0", {"a.txt": b"a"})).status_code == 201
    unknown = await an.get(f"{P}/builds", params={"before": "9.9.9"})
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (404, "not_found")
    empty = await an.get(f"{P}/builds", params={"before": ""})  # not "from the start": that would repeat the first page
    assert empty.status_code == 404
    assert (await an.get(f"{P}/revisions", params={"before": 3_000_000_000})).status_code == 422
    both = await an.get(f"{P}/revisions", params={"before": 2, "cursor": "Mg=="})
    assert (both.status_code, both.json()["error"]["code"]) == (422, "invalid_input")
    assert both.json()["error"]["fix"] == "Give either cursor or before."


async def test_a_build_of_another_project_is_unknown_here(hub: Hub) -> None:
    an, dev, *_ = await standard_project(hub)
    assert (await dev.post("/api/v1/projects", json={"name": "other"})).status_code == 201
    assert (await publish(dev, "1.0.0", {"a.txt": b"a"})).status_code == 201
    assert (await an.get("/api/v1/projects/other/builds", params={"before": "1.0.0"})).status_code == 404
