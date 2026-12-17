"""S1 and the access rules: login, sessions, tokens, members, structure rights (AC-4)."""

from tests.integration.conftest import OWNER_EMAIL, Hub
from tests.integration.helpers import P, push, standard_project


async def test_login_wrong_password_then_rate_limited(hub: Hub) -> None:
    await hub.owner()
    client = hub.client()
    for _ in range(5):
        assert (
            await client.post("/api/v1/auth/login", json={"email": OWNER_EMAIL, "password": "wrong-password!"})
        ).status_code == 401
    blocked = await client.post("/api/v1/auth/login", json={"email": OWNER_EMAIL, "password": "wrong-password!"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"


async def test_signed_in_change_needs_csrf_header(hub: Hub) -> None:
    owner = await hub.owner()
    del owner.headers["X-DevHub-Request"]
    response = await owner.post("/api/v1/machines", json={"name": "test-pc"})
    assert response.status_code == 403
    assert (await owner.get("/api/v1/me")).json()["kind"] == "user"


async def test_machine_token_works_until_revoked(hub: Hub) -> None:
    owner = await hub.owner()
    machine, _, machine_id = await hub.machine(owner, "test-pc")
    assert (await machine.get("/api/v1/me")).json() == {
        "kind": "machine",
        "name": "test-pc",
        "email": None,
        "workspace_role": "member",
    }
    assert (await owner.post(f"/api/v1/machines/{machine_id}/revoke")).status_code == 200
    gone = await machine.get("/api/v1/me")
    assert gone.status_code == 401 and gone.json()["error"]["code"] == "unauthenticated"


async def test_machine_cannot_manage_machines(hub: Hub) -> None:
    owner = await hub.owner()
    machine, _, _ = await hub.machine(owner, "dev-pc", "owner")
    assert (await machine.post("/api/v1/machines", json={"name": "x-pc"})).status_code == 403


async def test_member_cannot_create_project_or_change_structure(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await test.post("/api/v1/projects", json={"name": "other"})).status_code == 403
    refused = await test.post(f"{P}/folders", json={"path": "tmp"})
    assert refused.status_code == 403
    folders = (await test.get(f"{P}/folders")).json()
    knowledge = next(f for f in folders if f["path"] == "knowledge")
    assert (await test.patch(f"{P}/folders/{knowledge['id']}", json={"description": "x"})).status_code == 403
    activity = (await dev.get(f"{P}/activity", params={"refused": True})).json()["entries"]
    assert any(e["action"] == "create_folder" and e["actor"] == "test-pc" for e in activity)


async def test_member_creates_sub_folder_only_inside_open_folder(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    created = await test.post(f"{P}/folders", json={"path": "bench-notes/wheel-w30"})
    assert created.status_code == 201, created.text
    assert (await test.post(f"{P}/folders", json={"path": "knowledge/devices"})).status_code == 403


async def test_member_cannot_delete_files_or_manage_members(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/a.md": (b"# A\n", None)})).status_code == 200
    denied = await test.post(f"{P}/files:delete", json={"paths": ["knowledge/a.md"], "client_key": "k" * 10})
    assert denied.status_code == 403
    members = (await test.get(f"{P}/members")).json()
    test_id = next(m["machine_id"] for m in members if m["name"] == "test-pc")
    assert (await test.delete(f"{P}/members/{test_id}")).status_code == 403


async def test_machine_outside_project_sees_nothing(hub: Hub) -> None:
    owner, _, _, _, _ = await standard_project(hub)
    other, _, _ = await hub.machine(owner, "other-pc")
    response = await other.get(f"{P}/tree")
    assert response.status_code == 404
    assert (await other.get("/api/v1/projects")).json() == []
