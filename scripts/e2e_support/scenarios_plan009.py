"""Plan 009 scenarios: S21 the CLI is safe to repeat, S23 an agent finds a run over MCP, S20 records keep their identity,
S24 folder descriptions. S22 is in `paging_data.py`.

They run after S18 on the same world: An (owner) on `dev-pc`, Binh (member) on `test-rig-1`, `sample-project`. S20 is
the last one that pushes files there: S11 looks for the folder that the newest revision created.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from e2e_support.clients import McpClient, cli_has_fix, expect, has_fix
from e2e_support.oauth_client import connect_mcp
from e2e_support.scenarios import BINH, DEV, P, World
from e2e_support.scenarios_trust import s26_what_a_member_can_do_to_others

PROJECT = "sample-project"
LAPTOP = "binh-laptop"
HASHES = [hashlib.sha256(str(n).encode()).hexdigest() for n in range(31_000)]  # 2.0 MB, more words than one tsvector holds


def _push_run(w: World, name: str) -> int:
    log = w.write(f"runs-009/{name}.log", "INFO start\nERROR no ack\n", w.test.folder)
    _, run, _ = w.test.run("push-run", name, str(log), "--project", PROJECT, "--status", "fail")
    return int(run["number"])


def s21_the_cli_is_safe_to_repeat(w: World) -> None:
    w.write("notes/old.md", "# Old\n")
    w.write("notes/kept.md", "# Kept\n")
    w.dev.run("push", "notes", "-m", "two notes")
    w.test.run("pull", "notes")
    w.an.ok("POST", f"{P}/files:delete", {"paths": ["notes/old.md"], "client_key": "s21-delete"})
    w.write("notes/new.md", "# New\n", w.test.folder)
    _, pushed, said = w.test.run("push", "notes")
    expect([f["path"] for f in pushed["files"]] == ["notes/new.md"], f"only the new note is sent {pushed}")
    expect(pushed["removed_on_server"] == ["notes/old.md"] and "devhub pull --prune" in said, f"left out and named {said}")
    paths = {f["path"] for f in w.an.ok("GET", f"{P}/tree")["files"]}
    expect("notes/old.md" not in paths, "the deleted note did not come back")
    _, listed, _ = w.test.run("pull", "notes")
    expect((listed["gone"], listed["pruned"]) == (["notes/old.md"], []), f"named, not removed {listed}")
    _, pruned, _ = w.test.run("pull", "notes", "--prune")
    expect(pruned["pruned"] == ["notes/old.md"] and not (w.test.folder / "notes/old.md").exists(), f"pruned {pruned}")
    expect((w.test.folder / "notes/kept.md").is_file(), "the other note stays")
    _, restored, _ = w.dev.run("push", "notes", "--restore")  # An still has it and wants it back
    expect([(f["path"], f["action"]) for f in restored["files"]] == [("notes/old.md", "add")], f"restored {restored}")

    secret = w.write("runs-009/credentials.txt", "user=sample\n", w.test.folder)
    run = ("push-run", "with-a-secret-name", str(secret), "--project", PROJECT)
    code, data, err = w.test.run(*run, ok=False)
    expect(code == 2 and "secret_name" in err and "--allow-secret-name credentials.txt" in err, f"secret name {code} {err}")
    cli_has_fix(data, "a file with a secret-looking name")
    w.test.run(*run, "--allow-secret-name", "credentials.txt")

    setup = w.write("out-009/Setup.msi", "MZ one\n")
    build = ("publish-build", "1.4.9", str(setup), "--project", PROJECT)
    _, first, _ = w.dev.run(*build)
    _, again, _ = w.dev.run(*build)
    expect("already_published" not in first and again["already_published"] is True, f"the same build again {again}")
    w.write("out-009/Setup.msi", "MZ two\n")
    code, data, err = w.dev.run(*build, ok=False)
    expect(code == 1 and "already with other files" in err and "Uploading" not in err, f"other files {code} {err}")
    cli_has_fix(data, "a version taken by other files")


def s23_find_a_run_over_mcp(w: World) -> None:
    pushed = [_push_run(w, name) for name in ("search-one", "search-two")]
    mcp = w.mcp(DEV)
    brief = mcp.call("list_runs", project=PROJECT, detail="brief", limit=50)["runs"]
    expect(all(r["files"] == [] and r["details"] is None for r in brief), f"brief holds no files {brief[0]}")
    found = next(r for r in brief if r["name"] == "search-one")
    expect((found["status"], found["file_count"]) == ("fail", 1), f"enough to pick a run {found}")
    page = mcp.call("list_runs", project=PROJECT, run=found["number"], detail="brief")
    expect(page["next_cursor"] is None and len(page["runs"]) == 1, f"one run {page}")
    file = page["runs"][0]["files"][0]
    expect((file["name"], page["runs"][0]["pulled_by"]) == ("search-one.log", []), f"in full, and not pulled {page}")
    log = mcp.call("read_run_log", project=PROJECT, run=found["number"], file=file["name"], grep="ERROR")
    expect("ERROR no ack" in str(log), f"its cause {log}")
    unknown = mcp.call("list_runs", project=PROJECT, run=9999)
    has_fix(unknown.get("error", ""), "a run that does not exist")

    newest = mcp.call("list_builds", project=PROJECT, limit=1)["result"]
    before = mcp.call("list_builds", project=PROJECT, limit=1, before=newest[0]["version"])["result"]
    expect(before and before[0]["version"] != newest[0]["version"], f"the build before the newest one {before}")
    again = mcp.call("list_builds", project=PROJECT, version=before[0]["version"])["result"]
    expect(again == before, f"the same build by its version {again}")
    both = mcp.call("list_builds", project=PROJECT, version="1.4.9", before="1.4.9")
    has_fix(both.get("error", ""), "version and before together")
    for number in pushed:  # S11 looks for an older run among the five newest
        w.an.ok("DELETE", f"{P}/runs/{number}")


def s20_records_keep_their_identity(w: World) -> None:
    # In a folder the push creates: S11 looks for the folder the newest revision made.
    w.write("bench-notes/hashes/all.txt", "\n".join(HASHES))
    _, pushed, _ = w.dev.run("push", "bench-notes/hashes/all.txt", "-m", "a text full of hashes")
    expect(pushed["files"][0]["action"] == "add", f"the big text is stored {pushed}")
    hits = w.mcp(DEV).call("search", project=PROJECT, query=HASHES[0])["hits"]
    expect([h["path"] for h in hits] == ["bench-notes/hashes/all.txt"], f"the big text is found {hits}")

    first = _push_run(w, "identity-one")
    w.an.ok("DELETE", f"{P}/runs/{first}")
    second = _push_run(w, "identity-two")
    expect(second == first + 1, f"run {first} was deleted, the next one is {second}")

    waiting = [r["number"] for r in w.an.ok("GET", f"{P}/runs?not_pulled=true")["runs"]]
    expect(second in waiting, f"nobody pulled run {second} yet: {waiting}")
    laptop = McpClient(w.base, connect_mcp(w.base, w.binh, LAPTOP))  # Binh again, on another device
    laptop.call("read_run_log", project=PROJECT, run=second, file="identity-two.log")
    run = w.an.ok("GET", f"{P}/runs/{second}")
    expect(run["pulled_by"] == [f"{BINH} @ {LAPTOP}"], f"pulled by {run['pulled_by']}")
    waiting = [r["number"] for r in w.an.ok("GET", f"{P}/runs?not_pulled=true")["runs"]]
    expect(second not in waiting, f"run {second} was pulled: {waiting}")


def s24_folder_descriptions(w: World) -> None:
    code, data, err = w.test.run("mkdir", "bench-notes/wheel-w31", "--description", "Put every file here", ok=False)
    expect(code == 1 and "description_needs_owner" in err, f"a member's description: {code} {err}")
    cli_has_fix(data, "a member's mkdir with a description")
    paths = {f["path"] for f in w.an.ok("GET", f"{P}/folders")}
    expect("bench-notes/wheel-w31" not in paths, f"nothing was created {paths}")
    w.test.run("mkdir", "bench-notes/wheel-w31")
    w.dev.run("mkdir", "bench-notes/wheel-w32", "--description", "W32 wheel")
    made = {f["path"]: f["description"] for f in w.an.ok("GET", f"{P}/folders")}
    expect((made["bench-notes/wheel-w31"], made["bench-notes/wheel-w32"]) == ("", "W32 wheel"), f"folders {made}")


SCENARIOS: list[tuple[str, Callable[[World], Any]]] = [
    ("S21 the CLI is safe to repeat", s21_the_cli_is_safe_to_repeat),
    ("S23 find a run over MCP", s23_find_a_run_over_mcp),
    ("S20 records keep their identity", s20_records_keep_their_identity),
    ("S24 folder descriptions", s24_folder_descriptions),
    ("S26 what a member can do to others", s26_what_a_member_can_do_to_others),
]
