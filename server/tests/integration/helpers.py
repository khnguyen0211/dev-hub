"""Request builders shared by integration tests (multipart pushes, builds, runs, a standard project)."""

import hashlib
import json
import uuid

import httpx

from tests.integration.conftest import Hub

P = "/api/v1/projects/sample-project"


def manifest_parts(
    files: dict[str, tuple[bytes, int | None]],
    dry_run: bool = False,
    client_key: str | None = None,
    send: set[str] | None = None,
) -> dict:  # type: ignore[type-arg]
    entries = [
        {"path": p, "sha256": hashlib.sha256(c).hexdigest(), "size": len(c), "base_version": b}
        for p, (c, b) in files.items()
    ]
    manifest = {"client_key": client_key or uuid.uuid4().hex, "message": "test", "dry_run": dry_run, "files": entries}
    parts: dict = {"manifest": (None, json.dumps(manifest))}  # type: ignore[type-arg]
    if not dry_run:
        for index, (path, (content, _)) in enumerate(files.items()):
            if send is None or path in send:
                parts[f"file{index}"] = (path.rsplit("/", 1)[-1], content)
    return parts


async def push(client: httpx.AsyncClient, files: dict[str, tuple[bytes, int | None]], **kw) -> httpx.Response:  # type: ignore[no-untyped-def]
    return await client.post(f"{P}/pushes", files=manifest_parts(files, **kw))


async def publish(
    client: httpx.AsyncClient, version: str, files: dict[str, bytes], key: str | None = None
) -> httpx.Response:
    meta = {"version": version, "client_key": key or uuid.uuid4().hex, "git_commit": "9f2c1ab"}
    parts: dict = {"meta": (None, json.dumps(meta))}  # type: ignore[type-arg]
    for i, (name, content) in enumerate(files.items()):
        parts[f"file{i}"] = (name, content)
    return await client.post(f"{P}/builds", files=parts)


async def push_run(
    client: httpx.AsyncClient, name: str, build: str | None, files: dict[str, bytes], status: str = "fail"
) -> httpx.Response:
    meta = {
        "name": name,
        "client_key": uuid.uuid4().hex,
        "build": build,
        "status": status,
        "environment": {"device": "W30"},
    }
    parts: dict = {"meta": (None, json.dumps(meta))}  # type: ignore[type-arg]
    for i, (fname, content) in enumerate(files.items()):
        parts[f"file{i}"] = (fname, content)
    return await client.post(f"{P}/runs", files=parts)


async def standard_project(hub: Hub):  # type: ignore[no-untyped-def]
    """Owner, dev-pc (owner machine and project owner), test-pc (member).

    Folders: knowledge (.md only) and bench-notes (open, .md and .txt).
    """
    owner = await hub.owner()
    dev, dev_token, _ = await hub.machine(owner, "dev-pc", "owner")
    test, test_token, test_id = await hub.machine(owner, "test-pc", "member")
    assert (await dev.post("/api/v1/projects", json={"name": "sample-project"})).status_code == 201
    assert (await dev.put(f"{P}/members/{test_id}", json={"role": "member"})).status_code == 200
    response = await dev.post(
        f"{P}/folders:init",
        json={
            "folders": [
                {"path": "knowledge", "description": "How the product works", "allowed_extensions": [".md"]},
                {
                    "path": "bench-notes",
                    "description": "Notes from the bench",
                    "allowed_extensions": [".md", ".txt"],
                    "is_open": True,
                },
            ]
        },
    )
    assert response.status_code == 201, response.text
    return owner, dev, test, dev_token, test_token
