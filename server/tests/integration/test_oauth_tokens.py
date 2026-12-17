"""Codes, access and refresh tokens, revocation (plan 003 AC-3, D4.2, D7, requirements §9.8)."""

import asyncio
from datetime import timedelta

from sqlalchemy import func, select

from app.modules.devices.models import OAuthToken
from app.modules.oauth.models import OAuthClient, OAuthCode, OAuthRequest
from app.services import open_services
from tests.integration.conftest import Hub
from tests.integration.support_auth import Pkce, client_id, code_for, connect, exchange, refresh, request_id
from tests.integration.test_mcp import call, mcp_client


async def _me(hub: Hub, token: str) -> int:
    return (await hub.client(token).get("/api/v1/me")).status_code


async def test_the_whole_flow_reaches_mcp_and_rest(hub: Hub) -> None:
    """Metadata → register (no auth method, no scope) → authorize → connect → code → token → MCP and REST."""
    an = await hub.admin()
    await an.post("/api/v1/projects", json={"name": "sample-project"})
    _, tokens = await connect(hub, an, "dev-pc", token_endpoint_auth_method=None, scope=None)
    assert tokens["token_type"] == "Bearer" and tokens["expires_in"] == 3600 and tokens["scope"] == "devhub"
    async with mcp_client(hub, tokens["access_token"]) as client:
        projects = await call(client, "list_projects")
    assert [(p["name"], p["role"]) for p in projects["result"]] == [("sample-project", "owner")]
    me = (await hub.client(tokens["access_token"]).get("/api/v1/me")).json()
    assert (me["name"], me["is_admin"], me["device"]["name"]) == ("An Tran", True, "dev-pc")


async def test_code_needs_the_verifier_and_redirect_and_works_once(hub: Hub) -> None:
    an, http, pkce = await hub.admin(), hub.client(), Pkce()
    client = await client_id(http)
    code = await code_for(an, await request_id(http, client, pkce), "dev-pc")
    assert (await exchange(http, client, code, Pkce())).json()["error"] == "invalid_grant"
    moved = await exchange(http, client, code, pkce, redirect_uri="http://127.0.0.1:1/x")
    assert moved.status_code == 400
    other = await client_id(http)
    assert (await exchange(http, other, code, pkce)).json()["error"] == "invalid_grant"
    first = await exchange(http, client, code, pkce)
    assert first.status_code == 200 and await _me(hub, first.json()["access_token"]) == 200
    replay = await exchange(http, client, code, pkce)
    assert replay.json()["error"] == "invalid_grant"
    assert await _me(hub, first.json()["access_token"]) == 401  # the replay ended the grant


async def test_code_expires(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an, http, pkce = await hub.admin(), hub.client(), Pkce()
    client = await client_id(http)
    code = await code_for(an, await request_id(http, client, pkce), "dev-pc")
    clock.advance(timedelta(minutes=3))
    assert (await exchange(http, client, code, pkce)).json()["error"] == "invalid_grant"


async def test_two_exchanges_at_once_give_one_pair_and_then_end_the_grant(hub: Hub) -> None:
    an, http, pkce = await hub.admin(), hub.client(), Pkce()
    client = await client_id(http)
    code = await code_for(an, await request_id(http, client, pkce), "dev-pc")
    answers = await asyncio.gather(*[exchange(http, client, code, pkce) for _ in range(2)])
    assert sorted(a.status_code for a in answers) == [200, 400]
    won = next(a for a in answers if a.status_code == 200).json()
    assert await _me(hub, won["access_token"]) == 401


async def test_access_token_ends_after_an_hour_and_refresh_goes_on(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an = await hub.admin()
    client, tokens = await connect(hub, an, "dev-pc")
    clock.advance(timedelta(minutes=61))
    assert await _me(hub, tokens["access_token"]) == 401
    renewed = (await refresh(hub.client(), client, tokens["refresh_token"])).json()
    assert renewed["refresh_token"] != tokens["refresh_token"] and await _me(hub, renewed["access_token"]) == 200


async def test_refresh_reuse_is_allowed_once_within_a_minute(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    """Owner §9.8: two windows refreshing together both go on; a third use is theft and ends the grant."""
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    answers = await asyncio.gather(*[refresh(http, client, tokens["refresh_token"]) for _ in range(2)])
    assert [a.status_code for a in answers] == [200, 200]
    assert [await _me(hub, a.json()["access_token"]) for a in answers] == [200, 200]
    third = await refresh(http, client, tokens["refresh_token"])
    assert third.status_code == 400 and third.json()["error"] == "invalid_grant"
    assert [await _me(hub, a.json()["access_token"]) for a in answers] == [401, 401]
    assert (await refresh(http, client, answers[0].json()["refresh_token"])).status_code == 400


async def test_three_refreshes_at_once_end_the_grant(hub: Hub) -> None:
    """D7: the row lock orders them; the first rotates, the second is the one grace reuse, the third ends the grant
    (and with it the pairs the first two received)."""
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    answers = await asyncio.gather(*[refresh(http, client, tokens["refresh_token"]) for _ in range(3)])
    assert sorted(a.status_code for a in answers) == [200, 200, 400]
    assert [await _me(hub, a.json()["access_token"]) for a in answers if a.status_code == 200] == [401, 401]


async def test_refresh_reuse_after_the_grace_window_ends_the_grant(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    renewed = (await refresh(http, client, tokens["refresh_token"])).json()
    clock.advance(timedelta(seconds=61))
    assert (await refresh(http, client, tokens["refresh_token"])).status_code == 400
    assert await _me(hub, renewed["access_token"]) == 401


async def test_refresh_token_expires_after_thirty_days(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    clock.advance(timedelta(days=31))
    assert (await refresh(hub.client(), client, tokens["refresh_token"])).json()["error"] == "invalid_grant"


async def test_a_refresh_token_works_only_for_its_own_client(hub: Hub) -> None:
    http = hub.client()
    _, tokens = await connect(hub, await hub.admin(), "dev-pc")
    assert (await refresh(http, await client_id(http), tokens["refresh_token"])).status_code == 400
    assert await _me(hub, tokens["access_token"]) == 200


async def test_revoke_ends_the_grant_of_either_token(hub: Hub) -> None:
    an, http = await hub.admin(), hub.client()
    for device, kind in (("dev-pc", "refresh_token"), ("work-pc", "access_token")):
        client, tokens = await connect(hub, an, device)
        stranger = await client_id(http)
        ignored = await http.post("/revoke", data={"client_id": stranger, "client_secret": "", "token": tokens[kind]})
        assert ignored.status_code == 200 and await _me(hub, tokens["access_token"]) == 200
        done = await http.post("/revoke", data={"client_id": client, "client_secret": "", "token": tokens[kind]})
        assert done.status_code == 200, done.text
        assert await _me(hub, tokens["access_token"]) == 401
        assert (await refresh(http, client, tokens["refresh_token"])).status_code == 400


async def test_a_token_of_another_resource_is_refused(hub: Hub) -> None:
    _, tokens = await connect(hub, await hub.admin(), "dev-pc")
    async with hub.app.state.ctx.db.sessions() as session:
        for token in (await session.scalars(select(OAuthToken))).all():
            token.resource = "https://other.example.com/mcp"
        await session.commit()
    assert await _me(hub, tokens["access_token"]) == 401


async def _count(hub: Hub, model: type) -> int:
    async with hub.app.state.ctx.db.sessions() as session:
        return await session.scalar(select(func.count()).select_from(model)) or 0


async def test_cleanup_keeps_what_is_in_use(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    """D7: expired requests and codes, dead tokens after 7 days, unused clients after a day, idle after 30."""
    an, http = await hub.admin(), hub.client()
    used, tokens = await connect(hub, an, "dev-pc")
    await client_id(http)  # registered, never used

    async def cleanup() -> None:
        async with open_services(hub.app.state.ctx) as services:
            await services.tokens.cleanup()
        async with open_services(hub.app.state.ctx) as services:
            await services.oauth.cleanup()

    await cleanup()
    assert await _count(hub, OAuthClient) == 2
    clock.advance(timedelta(hours=25))
    await cleanup()
    assert (await _count(hub, OAuthClient), await _count(hub, OAuthRequest), await _count(hub, OAuthCode)) == (1, 0, 0)
    clock.advance(timedelta(days=20))
    await cleanup()
    tokens = (await refresh(http, used, tokens["refresh_token"])).json()  # still used: kept for 30 days more
    clock.advance(timedelta(days=29))
    await cleanup()
    assert (await refresh(http, used, tokens["refresh_token"])).status_code == 200
    clock.advance(timedelta(days=31 + 31))
    await cleanup()
    assert (await _count(hub, OAuthClient), await _count(hub, OAuthToken)) == (0, 0)
