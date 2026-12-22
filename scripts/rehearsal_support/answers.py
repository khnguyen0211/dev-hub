"""The data of the rehearsal and what the server answers about it (plan 009 D9.4)."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import quote

from e2e_support.clients import expect
from e2e_support.scenarios import P, World

ENDPOINTS = {
    "/projects": "/api/v1/projects", "/project": P, "/overview": f"{P}/overview", "/folders": f"{P}/folders",
    "/users": f"{P}/users", "/tree": f"{P}/tree", "/revisions": f"{P}/revisions",
    "/files/versions": f"{P}/files/versions?path=knowledge/flow.md",
    "/files/lines": f"{P}/files/lines?path=knowledge/flow.md", "/search": f"{P}/search?q=motor%20calibration",
    "/builds": f"{P}/builds", "/build": f"{P}/builds/1.0.0", "/runs": f"{P}/runs", "/activity": f"{P}/activity",
}
# Answers a release changes on purpose, with the requirement. Empty it after that release is in production.
ALLOWED_CHANGES: dict[str, str] = {}


def text_with_many_words() -> str:
    """58,000 different words, 1.9 MB: more than one tsvector holds (FR-1)."""
    return "\n".join(hashlib.md5(str(n).encode()).hexdigest() for n in range(58_000)) + "\n"


def fill(w: World) -> None:
    """Five pushes with a changed, a moved and a deleted file, three builds, four runs; the newest run is deleted."""
    w.write("knowledge/flow.md", "# Flow\nThe motor needs a calibration.\n")
    w.write("knowledge/old.md", "# Old\n")
    w.write("notes/bench.txt", "motor warm\n")
    w.dev.run("bind", "sample-project")
    w.dev.run("push")
    w.write("knowledge/flow.md", "# Flow\nThe motor needs a calibration.\nThen torque.\n")
    w.dev.run("push", "-m", "torque")
    w.write("notes/grüße.txt", "äöü\n")
    w.dev.run("push")
    w.an.ok("POST", f"{P}/files:move", {"moves": [{"from_path": "notes/bench.txt", "to_path": "notes/motor.txt"}],
                                        "client_key": "rehearsal-move"})
    w.an.ok("POST", f"{P}/files:delete", {"paths": ["knowledge/old.md"], "client_key": "rehearsal-delete"})
    for version in ("1.0.0", "1.1.0", "1.2.0"):
        w.dev.run("publish-build", version, str(w.write(f"out/{version}/setup.msi", f"MZ {version}\n" * 200)))
    for number in range(1, 5):
        log = w.write(f"logs/{number}/bench.log", f"INFO run {number}\nERROR motor stalled\n", w.test.folder)
        w.test.run("push-run", f"bench {number}", str(log), "--project", "sample-project", "--build", "1.1.0",
                   "--status", "fail")
    w.dev.run("pull-run", "2", "--project", "sample-project")
    w.an.ok("DELETE", f"{P}/runs/4")


def downloads(w: World) -> dict[str, str]:
    """The SHA-256 of every live file, build file and run file, downloaded again."""
    paths = [f"{P}/files/raw?path={quote(f['path'])}" for f in w.an.ok("GET", f"{P}/tree")["files"]]
    for build in w.an.ok("GET", f"{P}/builds"):
        paths += [f"{P}/builds/{build['version']}/files/{quote(f['name'])}" for f in build["files"]]
    for run in w.an.ok("GET", f"{P}/runs")["runs"]:
        paths += [f"{P}/runs/{run['number']}/files/{quote(f['name'])}" for f in run["files"]]
    found = {}
    for path in paths:
        with w.an.opener.open(urllib.request.Request(w.base + path), timeout=60) as response:
            found[path] = hashlib.sha256(response.read()).hexdigest()
    return found


def answers(w: World) -> dict[str, str]:
    return {name: json.dumps(w.an.ok("GET", path), indent=1, sort_keys=True, ensure_ascii=False)
            for name, path in ENDPOINTS.items()}


def expect_same(before: dict[str, str], after: dict[str, str], what: str) -> None:
    """Every answer is the one from before; the first different line of each other one is the message."""
    different = []
    for name, old in before.items():
        new = after.get(name, "(missing)")
        if old != new and name not in ALLOWED_CHANGES:
            pairs = zip((*old.splitlines(), "(end)"), (*new.splitlines(), "(end)"), strict=False)
            line = next(((a, b) for a, b in pairs if a != b), ("", ""))
            different.append(f"{name}: was {line[0].strip()!r}, is {line[1].strip()!r}")
    expect(not different, f"{what}: " + "; ".join(different))


def old_cli_works(w: World, folder: Path) -> dict[str, Any]:
    """Every command of the CLI that users have today, against the server that runs now."""
    w.dev.run("status")
    w.write("knowledge/flow.md", "# Flow\nWritten by the old CLI.\n")
    w.dev.run("push", "knowledge")
    w.dev.run("mkdir", "from-the-old-cli")
    w.dev.run("pull")
    w.dev.run("publish-build", "2.0.0", str(w.write("out/2.0.0/setup.msi", "MZ 2.0.0\n")))
    w.test.run("pull-build", "2.0.0", "--project", "sample-project", "--dest", str(folder / "builds"))
    log = w.write("logs/new/bench.log", "INFO after the upgrade\n", w.test.folder)
    _, run, _ = w.test.run("push-run", "after the upgrade", str(log), "--project", "sample-project")
    w.dev.run("pull-run", str(run["number"]), "--project", "sample-project", "--dest", str(folder / "runs"))
    return dict(run)
