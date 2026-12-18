"""Sign-in limits, CSRF and what each role may do in a project (S1, AC-4 of plan 001, with users)."""

from tests.integration.conftest import ADMIN_EMAIL, PASSWORD, Hub
from tests.integration.helpers import P, push, standard_project

WRONG = {"email": ADMIN_EMAIL, "password": "wrong-password!"}


async def test_login_wrong_password_then_rate_limited(hub: Hub) -> None:
    await hub.admin()
    client = hub.client()
    for _ in range(5):
        assert (await client.post("/api/v1/auth/login", json=WRONG)).status_code == 401
    blocked = await client.post("/api/v1/auth/login", json=WRONG)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"


async def test_changes_from_the_web_need_the_csrf_header(hub: Hub) -> None:
    an = await hub.admin()
    del an.headers["X-DevHub-Request"]
    for path, body in (
        ("/api/v1/projects", {"name": "sample-project"}),
        ("/api/v1/auth/login", {"email": ADMIN_EMAIL, "password": PASSWORD}),
        ("/api/v1/join/dhi_x", {"display_name": "X", "password": PASSWORD}),
        ("/api/v1/join/dhi_x/decline", None),
    ):
        assert (await an.post(path, json=body)).status_code == 403, path
    assert (await an.get("/api/v1/me")).status_code == 200


async def test_member_cannot_change_structure(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    refused = await test.post(f"{P}/folders", json={"path": "tmp"})
    assert refused.status_code == 403
    folders = (await test.get(f"{P}/folders")).json()
    knowledge = next(f for f in folders if f["path"] == "knowledge")
    assert (await test.patch(f"{P}/folders/{knowledge['id']}", json={"description": "x"})).status_code == 403
    activity = (await dev.get(f"{P}/activity", params={"refused": True})).json()["entries"]
    entry = next(e for e in activity if e["action"] == "create_folder")
    assert entry["actor"] == "Binh Le @ test-pc" and entry["via_device"] is True


async def test_member_creates_sub_folder_only_inside_open_folder(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    created = await test.post(f"{P}/folders", json={"path": "bench-notes/wheel-w30"})
    assert created.status_code == 201, created.text
    assert (await test.post(f"{P}/folders", json={"path": "knowledge/devices"})).status_code == 403


async def test_member_cannot_delete_files(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/a.md": (b"# A\n", None)})).status_code == 200
    denied = await test.post(f"{P}/files:delete", json={"paths": ["knowledge/a.md"], "client_key": "k" * 10})
    assert denied.status_code == 403


async def test_activity_is_filtered_by_user_or_device(hub: Hub) -> None:
    an, _, test, _, _ = await standard_project(hub)
    await test.post(f"{P}/folders", json={"path": "bench-notes/w30"})

    async def actors(who: str) -> set[str]:
        entries = (await an.get(f"{P}/activity", params={"who": who})).json()["entries"]
        return {e["actor"] for e in entries}

    assert await actors("BINH") == {"Binh Le", "Binh Le @ test-pc"}  # joined on the web, pushed from a device
    assert await actors("test-pc") == {"Binh Le @ test-pc"}
    assert await actors("100%_") == set()
