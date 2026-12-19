"""Plan 005 scenarios (tech design D9.5): S17 folders from a push, S18 the files of builds and runs.

They run after S12 on the same world: An (owner) on `dev-pc`, Binh (member) on `test-rig-1`, `sample-project` with
"Pushes create folders" on. Every refusal is checked for its cause and its fix (ADR 0014).
"""

from __future__ import annotations

import io
import uuid
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from e2e_support.clients import cli_has_fix, expect, has_fix
from e2e_support.scenarios import DEV, TEST, P, World

PROJECT = "sample-project"
EXE = b"MZ\x90\x00" + bytes(range(256)) * 64
NOTES = "# 1.5.0\n\n- Folders from a push\n- Archives are kept as they are\n"
SERVICE_LOG = "10:00:01 INFO start\n10:00:02 ERROR ffb timeout\n10:00:03 INFO stop\n"
INSTALLER_UTF16 = "Install start\r\nERROR: driver signature\r\nInstall end\r\n".encode("utf-16")  # with a BOM


def zipped(name: str, content: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, content)
    return buffer.getvalue()


def push_note(w: World, path: str) -> dict[str, Any]:
    note = {"path": path, "content": f"# {path}\nFound on W30.\n"}
    return w.mcp(TEST).call("push_files", project=PROJECT, files=[note], message="findings",
                            client_key=uuid.uuid4().hex, dry_run=False)


def s17_folders_from_a_push(w: World) -> None:
    done = push_note(w, "Logs/E2E-1/notes/findings.md")
    expect(done.get("created_folders") == ["Logs", "Logs/E2E-1", "Logs/E2E-1/notes"], f"a member's push {done}")

    w.an.ok("PATCH", P, {"push_creates_folders": False})
    refused = push_note(w, "Logs/E2E-9/findings.md")
    expect("error" in refused and "[outside_structure]" in refused["error"], f"setting off {refused}")
    has_fix(refused["error"], "push to a new folder with the setting off")
    w.an.ok("PATCH", P, {"push_creates_folders": True})

    clash = push_note(w, "logs/E2E-1/more.md")
    expect("error" in clash and "[name_case_clash]" in clash["error"] and "Logs/" in clash["error"], f"{clash}")
    has_fix(clash["error"], "push with another spelling of Logs/")

    w.write("Logs/E2E-3/summary.md", "# Summary\n")
    _, pushed, _ = w.dev.run("push", "Logs/E2E-3")
    expect(pushed.get("created_folders") == ["Logs/E2E-3"], f"devhub push names the created folders {pushed}")
    _, made, _ = w.test.run("mkdir", "Logs/E2E-2/deep")
    expect(made["path"] == "Logs/E2E-2/deep", f"a member's mkdir {made}")
    paths = {f["path"] for f in w.an.ok("GET", f"{P}/folders")}
    expect({"Logs/E2E-2", "Logs/E2E-2/deep"} <= paths and "logs" not in paths, f"folders {sorted(paths)}")


def _files(folder: Path, files: dict[str, bytes]) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (folder / name).write_bytes(content)
    return [str(folder / name) for name in files]


def s18_files_of_builds_and_runs(w: World) -> None:
    out = w.dev.folder / "out-150"
    given = _files(out, {"Setup.exe": EXE, "symbols.zip": zipped("a.pdb", b"x" * 4000),
                         "release-notes.md": NOTES.encode()})
    _, build, _ = w.dev.run("publish-build", "1.5.0", *given, "--commit", "9f2c1ab")
    kinds = {f["name"]: f["kind"] for f in build["files"]}
    expect(kinds == {"Setup.exe": "binary", "symbols.zip": "archive", "release-notes.md": "text"}, f"kinds {kinds}")
    _, pulled, _ = w.test.run("pull-build", "1.5.0", "--project", PROJECT)
    for name in kinds:  # the CLI checks each SHA-256; the bytes are the same too
        expect((Path(pulled["folder"]) / name).read_bytes() == (out / name).read_bytes(), f"pulled {name}")
    notes = w.an.ok("GET", f"{P}/builds/1.5.0/files/release-notes.md/lines")
    expect(notes["total_lines"] == 4 and notes["lines"][0]["text"] == "# 1.5.0", f"release notes {notes}")

    runs = w.test.folder / "runs-150"
    _, only_zip, _ = w.test.run("push-run", "smoke-zip", *_files(runs / "a", {"logs.zip": zipped("s.log", b"ERROR\n")}),
                                "--project", PROJECT, "--build", "1.5.0", "--status", "fail")
    expect((only_zip["errors_counted"], only_zip["error_count"]) == (False, 0), f"zip-only run {only_zip}")
    log = w.mcp(DEV).call("read_run_log", project=PROJECT, run=only_zip["number"], file="logs.zip")
    expect("error" in log and "[not_readable]" in log["error"], f"read_run_log on a zip {log}")
    expect(f"devhub pull-run {only_zip['number']}" in log["error"], f"the pull command is named {log}")
    has_fix(log["error"], "read_run_log on an archive")

    logs = _files(runs / "b", {"service.log": SERVICE_LOG.encode(), "installer.log": INSTALLER_UTF16})
    _, counted, _ = w.test.run("push-run", "smoke-logs", *logs, "--project", PROJECT, "--build", "1.5.0")
    expect((counted["errors_counted"], counted["error_count"]) == (True, 2), f"two logs, one UTF-16 {counted}")
    lines = w.mcp(DEV).call("read_run_log", project=PROJECT, run=counted["number"], file="installer.log", grep="ERROR")
    expect(lines.get("matches") == 1 and "ERROR: driver signature" in lines["content"], f"UTF-16 read {lines}")

    before = len(w.an.ok("GET", f"{P}/runs")["runs"])
    code, data, err = w.dev.run("publish-build", "1.5.1", str(out), "--project", PROJECT, ok=False)
    expect(code == 2 and "[folder_given]" in err, f"publish-build with a folder → {code} {err}")
    code, _, err = w.test.run("push-run", "folder", str(runs), "--project", PROJECT, ok=False)
    expect(code == 2 and "[folder_given]" in err and "zip" in err, f"push-run with a folder → {code} {err}")
    cli_has_fix(data, "publish-build with a folder")
    builds = [b["version"] for b in w.an.ok("GET", f"{P}/builds")]
    expect("1.5.1" not in builds and len(w.an.ok("GET", f"{P}/runs")["runs"]) == before, "nothing uploaded")


SCENARIOS: list[tuple[str, Callable[[World], Any]]] = [
    ("S17 folders from a push", s17_folders_from_a_push),
    ("S18 files of builds and runs", s18_files_of_builds_and_runs),
]
