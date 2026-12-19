"""Request builders shared by integration tests (multipart pushes, builds, runs, a standard project)."""

import hashlib
import json
import uuid

import httpx
from fastapi import FastAPI
from fastapi.routing import APIRoute

from tests.integration.conftest import Hub

P = "/api/v1/projects/sample-project"


def api_routes(app: FastAPI) -> list[APIRoute]:
    """Every REST route. FastAPI keeps included routers nested, so `app.routes` alone has none of them; the OpenAPI
    document is the proof that none is missed (a route inventory that finds nothing must not pass)."""

    def walk(routes) -> list[APIRoute]:  # type: ignore[no-untyped-def]
        found: list[APIRoute] = []
        for route in routes:
            if isinstance(route, APIRoute):
                found.append(route)
            elif (router := getattr(route, "original_router", None)) is not None:
                found += walk(router.routes)
        return found

    routes = walk(app.routes)
    documented = {(m.upper(), path) for path, item in app.openapi()["paths"].items() for m in item}
    listed = {(m, r.path_format) for r in routes if r.include_in_schema for m in r.methods or ()}
    assert listed == documented, sorted(listed ^ documented)
    return routes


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


async def add_user(owner: httpx.AsyncClient, user: httpx.AsyncClient, role: str = "member") -> None:
    """The owner invites the user's e-mail and the user accepts, both on the web."""
    email = (await user.get("/api/v1/me")).json()["email"]
    invited = await owner.post(f"{P}/invitations", json={"email": email, "role": role})
    assert invited.status_code == 201, invited.text
    accepted = await user.post(f"/api/v1/me/invitations/{invited.json()['invitation']['id']}/accept")
    assert accepted.status_code == 200, accepted.text


async def set_creates_folders(owner: httpx.AsyncClient, value: bool) -> None:
    """Sets the project's push_creates_folders (on by default) through PATCH /projects/{project}."""
    answer = await owner.patch(P, json={"push_creates_folders": value})
    assert answer.status_code == 200 and answer.json()["push_creates_folders"] is value, answer.text


async def standard_project(hub: Hub):  # type: ignore[no-untyped-def]
    """An (admin, owner of sample-project) on the web and on device dev-pc; Binh, a member, on device test-pc.

    Folders: knowledge (.md only) and bench-notes (open, .md and .txt). Returns (An's web client, An's device client,
    Binh's device client, An's device token, Binh's device token).
    """
    an = await hub.admin()
    dev, dev_token = await hub.device(an, "dev-pc")
    assert (await dev.post("/api/v1/projects", json={"name": "sample-project"})).status_code == 201
    binh = await hub.user("binh@example.com", "Binh Le")
    await add_user(an, binh)
    test, test_token = await hub.device(binh, "test-pc")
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
    return an, dev, test, dev_token, test_token
