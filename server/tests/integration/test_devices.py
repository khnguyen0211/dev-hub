"""A user's devices (plan 003 AC-6, FR-9, D5.6): list, reuse by name, revoke, last use."""

import asyncio
from datetime import timedelta

from sqlalchemy import select

from app.modules.devices.models import Device
from tests.integration.conftest import Hub
from tests.integration.helpers import P, push, standard_project
from tests.integration.support_auth import Pkce, client_id, connect, refresh, request_id
from tests.integration.test_mcp import mcp_client


async def test_list_shows_client_last_project_and_expiry(hub: Hub) -> None:
    an, dev, _, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/a.md": (b"# A\n", None)})
    (device,) = (await an.get("/api/v1/me/devices")).json()
    assert device["name"] == "dev-pc" and device["clients"] == ["Claude Code (dev-hub)"]
    assert device["last_project"] == "sample-project" and device["last_used_at"] and device["expires_at"]
    assert device["is_current"] is False
    assert (await dev.get("/api/v1/me/devices")).json()[0]["is_current"] is True


async def test_last_project_is_hidden_after_leaving_it(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    assert (await test.get(f"{P}/tree")).status_code == 200
    binh = await hub.sign_in("binh@example.com")
    await test.post(f"{P}/folders", json={"path": "bench-notes/w30"})
    assert (await binh.get("/api/v1/me/devices")).json()[0]["last_project"] == "sample-project"
    assert (await binh.post(f"{P}/leave")).status_code == 204
    assert (await binh.get("/api/v1/me/devices")).json()[0]["last_project"] is None


async def test_same_device_name_twice_reuses_one(hub: Hub) -> None:
    an, http = await hub.admin(), hub.client()
    requests = [await request_id(http, await client_id(http, client_name=f"c{i}"), Pkce()) for i in range(4)]
    answers = await asyncio.gather(
        *[an.post(f"/api/v1/connect/{r}/allow", json={"device_name": "dev-pc"}) for r in requests]
    )
    assert [a.status_code for a in answers] == [200] * 4, [a.text for a in answers]
    (device,) = (await an.get("/api/v1/me/devices")).json()
    assert device["clients"] == ["c0", "c1", "c2", "c3"]


async def test_two_users_may_use_the_same_device_name(hub: Hub) -> None:
    an = await hub.admin()
    binh = await hub.user("binh@example.com", "Binh Le")
    await hub.device(an, "dev-pc")
    await hub.device(binh, "dev-pc")
    assert len((await an.get("/api/v1/me/devices")).json()) == 1
    assert len((await binh.get("/api/v1/me/devices")).json()) == 1


async def test_revoke_ends_every_token_and_keeps_the_history(hub: Hub) -> None:
    an, dev, test, dev_token, _ = await standard_project(hub)
    await push(dev, {"knowledge/a.md": (b"# A\n", None)})
    client, tokens = await connect(hub, an, "dev-pc", client_name="devhub CLI (dev-pc)")
    (device,) = (await an.get("/api/v1/me/devices")).json()
    revoked = await an.post(f"/api/v1/me/devices/{device['id']}/revoke")
    assert revoked.status_code == 200 and revoked.json()["name"] == "dev-pc"
    for token in (dev_token, tokens["access_token"]):
        assert (await hub.client(token).get("/api/v1/me")).status_code == 401
    assert (await refresh(hub.client(), client, tokens["refresh_token"])).json()["error"] == "invalid_grant"
    async with hub.app.router.lifespan_context(hub.app):
        mcp = await hub.client(dev_token).post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert mcp.status_code == 401
    assert (await an.get("/api/v1/me/devices")).json() == []
    assert (await an.post(f"/api/v1/me/devices/{device['id']}/revoke")).status_code == 404
    assert (await test.get(f"{P}/tree")).json()["files"][0]["pushed_by"] == "An Tran @ dev-pc"
    await hub.device(an, "dev-pc")  # the name is free again
    assert len((await an.get("/api/v1/me/devices")).json()) == 1


async def test_another_users_device_is_not_found(hub: Hub) -> None:
    an = await hub.admin()
    binh = await hub.user("binh@example.com", "Binh Le")
    await hub.device(an, "dev-pc")
    (device,) = (await an.get("/api/v1/me/devices")).json()
    assert (await binh.post(f"/api/v1/me/devices/{device['id']}/revoke")).status_code == 404


async def test_last_use_is_written_at_most_once_a_minute(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    dev, token = await hub.device(await hub.admin(), "dev-pc")

    async def last_used():  # type: ignore[no-untyped-def]
        async with hub.app.state.ctx.db.sessions() as session:
            return await session.scalar(select(Device.last_used_at))

    await dev.get("/api/v1/me")
    first = await last_used()
    clock.advance(timedelta(seconds=30))
    await dev.get("/api/v1/me")
    assert await last_used() == first
    clock.advance(timedelta(seconds=31))
    async with mcp_client(hub, token) as client:  # MCP calls count as well
        await client.list_tools()
    assert await last_used() == first + timedelta(seconds=61)
