"""S22, the data half: a project with more than one page of everything, sent over the API as the web's own session.

`web/e2e/s22-paging.spec.ts` then loads all of it in the browser. Runs, builds and files are sent one after another, so run #1
is the oldest one and `1.0.0` the oldest build.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
import uuid

from e2e_support.clients import expect
from e2e_support.scenarios import World

PROJECT = "paging-project"
Q = f"/api/v1/projects/{PROJECT}"
RUNS = BUILDS = 130
FILES = 1_100
FILES_PER_PUSH = 550


def _send(w: World, path: str, field: str, meta: dict[str, object], files: dict[str, bytes]) -> None:
    """One multipart upload: the JSON part `field`, then the files."""
    boundary = uuid.uuid4().hex
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{json.dumps(meta)}\r\n'.encode()]
    for index, (name, content) in enumerate(files.items()):
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="file{index}"; filename="{name}"\r\n\r\n'
        parts += [head.encode(), content, b"\r\n"]
    request = urllib.request.Request(w.base + path, data=b"".join([*parts, f"--{boundary}--\r\n".encode()]), method="POST")
    request.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    request.add_header("X-DevHub-Request", "1")
    with w.an.opener.open(request, timeout=120) as response:  # a refusal is an HTTPError: the scenario fails with it
        response.read()


def s22_a_project_with_many_pages(w: World) -> None:
    w.an.ok("POST", "/api/v1/projects", {"name": PROJECT, "description": "More than one page of everything"})
    paths = [f"notes/{n // 100:02}/note-{n:04}.md" for n in range(FILES)]
    for start in range(0, FILES, FILES_PER_PUSH):
        contents = {path: f"# {path}\n".encode() for path in paths[start:start + FILES_PER_PUSH]}
        entries = [{"path": p, "sha256": hashlib.sha256(c).hexdigest(), "size": len(c), "base_version": None}
                   for p, c in contents.items()]
        manifest = {"client_key": f"s22-files-{start}", "message": "notes", "dry_run": False, "files": entries}
        _send(w, f"{Q}/pushes", "manifest", manifest, {p.rsplit("/", 1)[1]: c for p, c in contents.items()})
    for n in range(BUILDS):
        _send(w, f"{Q}/builds", "meta", {"version": f"1.0.{n}", "client_key": f"s22-build-{n:03}"}, {"setup.txt": b"build %d\n" % n})
    for n in range(1, RUNS + 1):
        meta = {"name": f"paging-{n}", "client_key": f"s22-run-{n:04}", "build": "1.0.0" if n % 2 else None, "status": "pass"}
        _send(w, f"{Q}/runs", "meta", meta, {"bench.log": b"INFO run %d\n" % n})
    page = w.an.ok("GET", f"{Q}/builds?limit=100")
    older = w.an.ok("GET", f"{Q}/builds?limit=100&before={page[-1]['version']}")
    versions = [b["version"] for b in page + older]
    expect(versions == [f"1.0.{n}" for n in reversed(range(BUILDS))], f"every build once, newest first {versions}")
    (project,) = [p for p in w.an.ok("GET", "/api/v1/projects") if p["name"] == PROJECT]
    counts = (project["file_count"], project["build_count"], project["run_count"])
    expect(counts == (FILES, BUILDS, RUNS), f"counts {counts}")
