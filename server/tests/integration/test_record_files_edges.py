"""Edges of the files of builds and runs (plan 005 D5.3, tasks I24): a run with no file, a case clash through MCP, and
a build file recorded before plan 005 (kind guessed from its name, no line count) measured once from its content.
A user with no role gets 404 on the build lines route too: test_membership_access.py walks every project route."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.integration.conftest import TEST_DB, Hub
from tests.integration.helpers import P, publish, push_run, standard_project
from tests.integration.test_mcp import mcp_client

NOTES = b"# 2.0\n- one\n- two\n"


async def test_a_run_may_hold_no_file(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    run = await push_run(test, "manual-check", None, {}, status="pass")
    assert run.status_code == 201, run.text
    assert (run.json()["files"], run.json()["errors_counted"]) == ([], False)


async def test_mcp_push_run_refuses_a_case_clash_and_stores_nothing(hub: Hub) -> None:
    _, dev, _, dev_token, _ = await standard_project(hub)
    logs = [{"name": "Service.log", "content": "INFO a\n"}, {"name": "service.log", "content": "INFO b\n"}]
    async with mcp_client(hub, dev_token) as client:
        result = await client.call_tool(
            "push_run", {"project": "sample-project", "name": "clash", "client_key": "clash-0001", "logs": logs}
        )
    text_out = result.content[0].text  # type: ignore[union-attr]
    assert result.is_error and "invalid_input: service.log differs only in letter case from Service.log" in text_out
    assert "Fix: " in text_out and "service-2.log" in text_out
    assert (await dev.get(f"{P}/runs")).json()["runs"] == []


async def _as_before_plan_005(name: str, kind: str) -> None:
    """The row as migration 0005 left a file recorded earlier: kind from its name, no line count."""
    engine = create_async_engine(TEST_DB)
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE build_files SET kind = :kind, line_count = NULL WHERE name = :name"),
            {"kind": kind, "name": name},
        )
    await engine.dispose()


async def test_a_text_file_recorded_before_plan_005_is_measured_once(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await publish(dev, "2.0", {"README": NOTES, "Setup.exe": b"MZ\x90\x00" + bytes(300)})).status_code == 201
    await _as_before_plan_005("README", "text")  # a name without an extension: measured as text
    await _as_before_plan_005("Setup.exe", "text")  # a wrong guess: its content is binary

    lines = await test.get(f"{P}/builds/2.0/files/README/lines")
    assert lines.status_code == 200, lines.text
    assert (lines.json()["total_lines"], lines.json()["lines"][1]["text"]) == (3, "- one")
    refused = await test.get(f"{P}/builds/2.0/files/Setup.exe/lines")
    assert refused.status_code == 422 and refused.json()["error"]["cause"].startswith("Setup.exe is a binary file")

    files = {f["name"]: f["kind"] for f in (await test.get(f"{P}/builds")).json()[0]["files"]}
    assert files == {"README": "text", "Setup.exe": "binary"}  # the measure was kept: no second scan
    engine = create_async_engine(TEST_DB)
    async with engine.connect() as conn:
        counts = dict((await conn.execute(text("SELECT name, line_count FROM build_files"))).all())
    await engine.dispose()
    assert counts == {"README": 3, "Setup.exe": None}
