"""A list needs the same number of statements for 3 rows and for 30, and never reads a file's text (plan 009 FR-12)."""

from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import undefer

from app.modules.files.models import FileVersion
from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project
from tests.integration.statement_support import statements

LISTS = {
    "tree": f"{P}/tree",
    "file versions": f"{P}/files/versions?path=bench-notes/note-0.md",
    "revisions": f"{P}/revisions",
    "builds": f"{P}/builds",
    "runs": f"{P}/runs",
    "overview": f"{P}/overview",
    "projects": "/api/v1/projects",
}


async def _rows(dev: httpx.AsyncClient, test: httpx.AsyncClient, start: int, stop: int) -> None:
    """Rows start…stop-1 of everything: a pushed file, a build of two files, a run with a log that the other device
    pulled."""
    for n in range(start, stop):
        version = f"1.0.{n}"
        for sent in (
            await push(dev, {f"bench-notes/note-{n}.md": (f"note {n}\n".encode(), None)}),
            await publish(dev, version, {"Setup.msi": b"MZ\x00" + bytes([n]), "notes.txt": b"one\n"}),
            await push_run(test, f"run {n}", version, {"app.log": b"INFO\nERROR x\n", "b.log": b"INFO\n"}),
        ):
            assert sent.status_code in (200, 201), sent.text
        pulled = await dev.get(f"{P}/runs/{sent.json()['number']}/files/app.log")
        assert pulled.status_code == 200


async def _measure(app: Any, client: httpx.AsyncClient) -> dict[str, list[str]]:
    seen = {}
    for name, url in LISTS.items():
        with statements(app) as found:
            assert (await client.get(url)).status_code == 200
        assert found, f"{name}: the listener saw nothing"
        seen[name] = list(found)
    return seen


async def test_a_list_needs_the_same_statements_for_3_and_30_rows(app: Any, hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    await _rows(dev, test, 0, 3)
    few = await _measure(app, an)
    await _rows(dev, test, 3, 30)
    many = await _measure(app, an)
    counts = {name: (len(few[name]), len(many[name])) for name in LISTS}
    assert all(a == b for a, b in counts.values()), counts
    for name, found in many.items():
        for sql in found:
            rest = sql.replace("text_content IS NOT NULL", "")
            assert "text_content" not in rest and ".search" not in rest, f"{name} reads texts: {sql}"


async def test_reading_the_text_by_accident_is_an_error(app: Any, hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/a.md": (b"# A\n", None)})).status_code == 200
    async with app.state.ctx.db.sessions() as session:
        version = await session.scalar(select(FileVersion))
        with pytest.raises(InvalidRequestError, match="raiseload"):
            _ = version.text_content
        loaded = await session.scalar(
            select(FileVersion).options(undefer(FileVersion.text_content)).execution_options(populate_existing=True)
        )
        assert loaded.text_content == "# A\n"
