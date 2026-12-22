"""One fixed project and its answers over REST (plan 009 D9.2), compared with the files in `golden/`.

The files hold what version 0.3.0 answered. A change that moves one of them is a contract or behaviour change:
it is named in the plan that makes it, or it is a regression. `DEVHUB_WRITE_GOLDEN=1` writes them again.
"""

import json
import re
from pathlib import Path
from typing import Any

import httpx

from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project

GOLDEN = Path(__file__).resolve().parent / "golden"
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)")
TOKEN = re.compile(r"\bdh[a-z]_[A-Za-z0-9_-]+")

# name of the golden file → (path, query)
ENDPOINTS: dict[str, tuple[str, dict[str, Any]]] = {
    "projects": ("/api/v1/projects", {}),
    "project": (P, {}),
    "overview": (f"{P}/overview", {}),
    "folders": (f"{P}/folders", {}),
    "users": (f"{P}/users", {}),
    "tree": (f"{P}/tree", {}),
    "revisions": (f"{P}/revisions", {}),
    "file-versions": (f"{P}/files/versions", {"path": "knowledge/protocol.md"}),
    "file-lines": (f"{P}/files/lines", {"path": "bench-notes/bench.txt", "from": 2, "limit": 2}),
    "search": (f"{P}/search", {"q": "calibration motor"}),
    "builds": (f"{P}/builds", {}),
    "build": (f"{P}/builds/1.0.0", {}),
    "runs": (f"{P}/runs", {}),
    "activity": (f"{P}/activity", {}),
}


async def sample_history(hub: Hub) -> httpx.AsyncClient:
    """Three pushes with a changed and a deleted file, two builds, three runs, one pulled, one refused push."""
    _, dev, test, _, _ = await standard_project(hub)
    protocol = b"# Protocol\n\nThe motor starts with a calibration.\nTorque follows.\n"
    bench = b"first line\nmotor warm\ncalibration of the motor done\nlast line\n"
    for sent in (
        await push(
            dev,
            {
                "knowledge/protocol.md": (protocol, None),
                "bench-notes/bench.txt": (bench, None),
                "bench-notes/old.txt": (b"old\n", None),
            },
        ),
        await publish(dev, "1.0.0", {"Setup.msi": b"MZ\x00\x01", "notes.txt": b"one\ntwo\n"}),
        await push(dev, {"knowledge/protocol.md": (protocol + b"Revision two.\n", 1)}),
        await push_run(test, "smoke", "1.0.0", {"app.log": b"INFO start\nERROR motor stalled\n"}),
        await push_run(test, "smoke again", "1.0.0", {"app.log": b"INFO start\n"}, status="pass"),
        await dev.post(f"{P}/files:delete", json={"paths": ["bench-notes/old.txt"], "client_key": "golden-delete"}),
        await publish(dev, "1.1.0", {"Setup.msi": b"MZ\x00\x02"}),
        await push_run(dev, "without a build", None, {"screen.png": b"\x89PNG\r\n\x1a\n\x00"}, status="pass"),
    ):
        assert sent.status_code in (200, 201), sent.text
    assert (await push(test, {"knowledge/tool.exe": (b"MZ\x00", None)})).status_code == 422
    assert (await dev.get(f"{P}/runs/1/files/app.log")).status_code == 200  # marks run 1 pulled
    return dev


def masked(answer: Any) -> str:
    text = json.dumps(answer, indent=1, ensure_ascii=False, sort_keys=True)
    return TOKEN.sub("<token>", TIME.sub("<time>", UUID.sub("<id>", text))) + "\n"
