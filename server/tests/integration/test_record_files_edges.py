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


async def test_a_build_file_recorded_before_plan_005_is_measured_once(hub: Hub) -> None:
    """Rows as migration 0005 left them (kind from the name, no line count): a `.md` is measured once and read; a
    `.log` whose bytes are binary is refused and kept as binary; `README` (no known extension) was set to binary by the
    migration and stays refused: re-publish it (tech design "Old rows with a guessed kind", tasks I27)."""
    _, dev, test, _, _ = await standard_project(hub)
    files = {"notes.md": NOTES, "trace.log": b"MZ\x90\x00" + bytes(300), "README": NOTES}
    assert (await publish(dev, "2.0", files)).status_code == 201
    await _as_before_plan_005("notes.md", "text")
    await _as_before_plan_005("trace.log", "text")
    await _as_before_plan_005("README", "binary")

    lines = await test.get(f"{P}/builds/2.0/files/notes.md/lines")
    assert lines.status_code == 200, lines.text
    assert (lines.json()["total_lines"], lines.json()["lines"][1]["text"]) == (3, "- one")
    for name in ("trace.log", "README"):
        refused = await test.get(f"{P}/builds/2.0/files/{name}/lines")
        assert refused.status_code == 422 and refused.json()["error"]["cause"].startswith(f"{name} is a binary file")

    kinds = {f["name"]: f["kind"] for f in (await test.get(f"{P}/builds")).json()[0]["files"]}
    assert kinds == {"notes.md": "text", "trace.log": "binary", "README": "binary"}  # the measure was kept
    engine = create_async_engine(TEST_DB)
    async with engine.connect() as conn:
        counts = dict((await conn.execute(text("SELECT name, line_count FROM build_files"))).all())
    await engine.dispose()
    assert counts == {"notes.md": 3, "trace.log": None, "README": None}


async def test_list_files_takes_a_folder_in_any_letter_case(hub: Hub) -> None:
    """Names ignore letter case everywhere (D10.4): an agent told "the logs folder" finds `Logs/` (eval
    findings-in-a-new-ticket-folder, plan 005 T14: a lower-case folder answered no file and no hint)."""
    _, dev, _, dev_token, _ = await standard_project(hub)
    note = {"path": "knowledge/Flow.md", "content": "# Flow\n"}
    async with mcp_client(hub, dev_token) as client:
        await client.call_tool(
            "push_files",
            {
                "project": "sample-project",
                "files": [note],
                "message": "m",
                "client_key": "flow-00001",
                "dry_run": False,
            },
        )
        listed = await client.call_tool("list_files", {"project": "sample-project", "folder": "KNOWLEDGE"})
    paths = [f["path"] for f in listed.structured_content["files"]]  # type: ignore[index]
    assert paths == ["knowledge/Flow.md"]
    rest = (await dev.get(f"{P}/tree", params={"folder": "Knowledge/"})).json()
    assert [f["path"] for f in rest["files"]] == ["knowledge/Flow.md"]
