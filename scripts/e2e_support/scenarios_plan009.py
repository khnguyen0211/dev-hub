"""Plan 009 scenarios: S20 records keep their identity, S24 folder descriptions.

They run after S18 on the same world: An (owner) on `dev-pc`, Binh (member) on `test-rig-1`, `sample-project`.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from e2e_support.clients import McpClient, cli_has_fix, expect
from e2e_support.oauth_client import connect_mcp
from e2e_support.scenarios import BINH, DEV, P, World

PROJECT = "sample-project"
LAPTOP = "binh-laptop"
HASHES = [hashlib.sha256(str(n).encode()).hexdigest() for n in range(31_000)]  # 2.0 MB, more words than one tsvector holds


def _push_run(w: World, name: str) -> int:
    log = w.write(f"runs-009/{name}.log", "INFO start\nERROR no ack\n", w.test.folder)
    _, run, _ = w.test.run("push-run", name, str(log), "--project", PROJECT, "--status", "fail")
    return int(run["number"])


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
    ("S20 records keep their identity", s20_records_keep_their_identity),
    ("S24 folder descriptions", s24_folder_descriptions),
]
