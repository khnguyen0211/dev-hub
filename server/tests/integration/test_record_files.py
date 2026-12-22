"""S4, S5: the files of builds and runs (plan 005 FR-6 to FR-9, D5.3): kinds, readable text, archives never opened,
names refused with every problem listed, through REST and MCP."""

import io
import zipfile

from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push_run, standard_project
from tests.integration.test_mcp import mcp_client

EXE = b"MZ\x90\x00" + bytes(range(256)) * 20
NOTES = b"# 1.4.3-rc1\n" + b"".join(f"- change {i}\n".encode() for i in range(1, 250))
SERVICE_LOG = b"10:00:01 INFO start\n10:00:02 ERROR ffb timeout\n10:00:03 INFO stop\n"
INSTALLER_UTF16 = "Install start\r\nERROR: driver signature\r\nInstall end\r\n".encode("utf-16")  # with a BOM


def zipped(name: str, content: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, content)
    return buffer.getvalue()


async def test_build_files_have_kinds_and_text_files_are_readable(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    files = {"Setup.exe": EXE, "symbols.zip": zipped("a.pdb", b"x" * 100), "release-notes.md": NOTES}
    built = await publish(dev, "1.4.3-rc1", files)
    assert built.status_code == 201, built.text
    kinds = {f["name"]: f["kind"] for f in built.json()["files"]}
    assert kinds == {"Setup.exe": "binary", "symbols.zip": "archive", "release-notes.md": "text"}
    listed = (await test.get(f"{P}/builds")).json()[0]["files"]
    assert {f["name"]: f["kind"] for f in listed} == kinds

    lines = await test.get(f"{P}/builds/1.4.3-rc1/files/release-notes.md/lines", params={"from": 2, "limit": 3})
    assert lines.status_code == 200, lines.text
    body = lines.json()
    assert (body["version"], body["file"], body["total_lines"], body["from_line"]) == (
        "1.4.3-rc1",
        "release-notes.md",
        250,
        2,
    )
    assert [(line["n"], line["text"]) for line in body["lines"]] == [
        (2, "- change 1"),
        (3, "- change 2"),
        (4, "- change 3"),
    ]
    assert body["next_from_line"] == 5 and body["published_by"] == "An Tran @ dev-pc"
    grep = (await test.get(f"{P}/builds/1.4.3-rc1/files/release-notes.md/lines", params={"grep": "change 24"})).json()
    assert [line["n"] for line in grep["lines"]] == [25, *range(241, 251)]

    for name, kind in (("symbols.zip", "an archive"), ("Setup.exe", "a binary")):
        refused = await test.get(f"{P}/builds/1.4.3-rc1/files/{name}/lines")
        assert refused.status_code == 422, refused.text
        error = refused.json()["error"]
        assert error["code"] == "invalid_input" and error["details"]["problems"][0]["code"] == "not_readable"
        assert error["cause"].startswith(f"{name} is {kind} file")
        assert error["fix"] == "Download it with `devhub pull-build 1.4.3-rc1` and open it on your computer."
    missing = await test.get(f"{P}/builds/1.4.3-rc1/files/nope.md/lines")
    assert missing.status_code == 404 and "release-notes.md" in missing.json()["error"]["fix"]
    assert (await test.get(f"{P}/builds/9.9/files/a.md/lines")).status_code == 404


async def test_run_of_only_an_archive_is_not_counted_and_not_readable(hub: Hub) -> None:
    _, dev, test, dev_token, _ = await standard_project(hub)
    run = await push_run(test, "smoke-ffb", None, {"abcd.zip": zipped("service.log", SERVICE_LOG)})
    assert run.status_code == 201, run.text
    body = run.json()
    assert (body["error_count"], body["errors_counted"]) == (0, False)
    assert body["files"][0]["kind"] == "archive" and body["files"][0]["is_text"] is False
    refused = await dev.get(f"{P}/runs/1/files/abcd.zip/lines")
    assert refused.status_code == 422
    error = refused.json()["error"]
    assert error["details"]["problems"][0] == {
        "path": "abcd.zip",
        "code": "not_readable",
        "message": "abcd.zip is an archive file; dev-hub reads text files only and never opens archives.",
        "fix": "Download it with `devhub pull-run 1` and open it on your computer.",
    }
    async with mcp_client(hub, dev_token) as client:
        result = await client.call_tool("read_run_log", {"project": "sample-project", "run": 1, "file": "abcd.zip"})
        page = await client.call_tool("list_runs", {"project": "sample-project"})
    text = result.content[0].text  # type: ignore[union-attr]
    assert result.is_error and "invalid_input: abcd.zip is an archive file" in text
    assert "Fix: Download it with `devhub pull-run 1`" in text and "[not_readable]" in text
    listed = page.structured_content["runs"][0]  # type: ignore[index]
    assert listed["errors_counted"] is False and listed["files"][0]["kind"] == "archive"


async def test_run_of_logs_one_utf16_is_readable_and_counted(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    files = {"service.log": SERVICE_LOG, "installer.log": INSTALLER_UTF16, "env.json": b'{"os": "Windows 11"}'}
    run = await push_run(test, "smoke-ffb-retry", None, files)
    assert run.status_code == 201, run.text
    body = run.json()
    assert (body["error_count"], body["errors_counted"]) == (2, True)
    assert {f["name"]: (f["kind"], f["error_count"]) for f in body["files"]} == {
        "service.log": ("text", 1),
        "installer.log": ("text", 1),
        "env.json": ("text", 0),
    }
    lines = (await dev.get(f"{P}/runs/1/files/installer.log/lines")).json()
    assert [line["text"] for line in lines["lines"]] == ["Install start", "ERROR: driver signature", "Install end"]


async def test_a_run_takes_up_to_100_files(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    many = await push_run(test, "many", None, {f"part-{i:03}.log": b"INFO ok\n" for i in range(100)})
    assert many.status_code == 201, many.text
    assert len(many.json()["files"]) == 100


async def test_names_are_refused_with_every_problem_and_nothing_is_stored(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    refused = await push_run(test, "bad", None, {"logs/a.log": b"x", "Service.log": b"x", "service.log": b"y"})
    assert refused.status_code == 422, refused.text
    error = refused.json()["error"]
    assert error["cause"] == "2 of the 3 files of this run have a problem; nothing was stored."
    problems = [(p["path"], p["code"]) for p in error["details"]["problems"]]
    assert problems == [("logs/a.log", "invalid_name"), ("service.log", "name_case_clash")]
    assert "zip the folder" in error["details"]["problems"][0]["fix"]
    too_many = await push_run(test, "too-many", None, {f"p{i}.log": b"x" for i in range(101)})
    assert too_many.status_code == 422
    assert too_many.json()["error"]["details"]["problems"][0]["code"] == "too_many_files"
    build = await publish(dev, "2.0", {"Release/Setup.exe": EXE})
    assert build.status_code == 422 and build.json()["error"]["details"]["problems"][0]["code"] == "invalid_name"
    assert (await dev.get(f"{P}/runs")).json()["runs"] == []
    assert (await dev.get(f"{P}/builds")).json() == []


async def test_a_run_with_logs_of_windows_tools_is_read_and_counted(hub: Hub) -> None:
    """FR-6: UTF-16 without a BOM and ANSI text are text: counted, read by lines and filtered."""
    _, dev, test, _, _ = await standard_project(hub)
    log = "Prüfstand läuft\r\nERROR Störung an Motor 2\r\nfertig\r\n"
    sent = await push_run(
        test, "windows", None, {"wide.log": log.encode("utf-16-le"), "ansi.log": log.encode("cp1252")}
    )
    assert sent.status_code == 201, sent.text
    assert {f["name"]: (f["kind"], f["error_count"]) for f in sent.json()["files"]} == {
        "ansi.log": ("text", 1),
        "wide.log": ("text", 1),
    }
    for name in ("wide.log", "ansi.log"):
        found = await dev.get(f"{P}/runs/1/files/{name}/lines", params={"grep": "störung"})
        assert found.json()["lines"] == [{"n": 2, "text": "ERROR Störung an Motor 2"}], found.text
