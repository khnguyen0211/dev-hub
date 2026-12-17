"""Authorization and the connect page (plan 003 AC-3, D5.3, D5.4, D7): view, allow, deny and every refusal."""

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.infra.rate_limit import RateLimiter
from app.modules.devices.models import Device, OAuthGrant
from app.modules.devices.tokens import TokensService
from app.modules.oauth.models import OAuthRequest
from tests.integration.conftest import Hub
from tests.integration.support_auth import Pkce, authorize, client_id, query, request_id


async def _request(hub: Hub, **registration: object) -> str:
    http = hub.client()
    return await request_id(http, await client_id(http, **registration), Pkce())


async def test_view_shows_who_asks_and_what_it_reaches(hub: Hub) -> None:
    an = await hub.admin()
    await an.post("/api/v1/projects", json={"name": "sample-project"})
    view = (await an.get(f"/api/v1/connect/{await _request(hub)}")).json()
    assert view["client_name"] == "Claude Code (dev-hub)" and view["redirect_host"] == "127.0.0.1:53682"
    assert view["devices"] == [] and view["projects"] == [{"name": "sample-project", "role": "owner"}]


async def test_suggested_device_from_the_client_name_or_the_last_used(hub: Hub) -> None:
    an = await hub.admin()
    first = await _request(hub, client_name="devhub CLI (dev-pc)")
    assert (await an.get(f"/api/v1/connect/{first}")).json()["suggested_device"] == "dev-pc"
    plain = await _request(hub, client_name="Claude Code (dev-hub)")  # what Claude Code registers: server name
    assert (await an.get(f"/api/v1/connect/{plain}")).json()["suggested_device"] is None
    await hub.device(an, "work-pc")
    view = (await an.get(f"/api/v1/connect/{plain}")).json()
    assert view["suggested_device"] == "work-pc" and view["devices"] == ["work-pc"]


async def test_a_request_is_decided_once(hub: Hub) -> None:
    an = await hub.admin()
    request = await _request(hub)
    answers = await asyncio.gather(
        *[an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "dev-pc"}) for _ in range(3)]
    )
    assert sorted(a.status_code for a in answers) == [200, 404, 404]
    refused = next(a for a in answers if a.status_code == 404).json()["error"]
    assert refused["details"]["reason"] == "connect_request_invalid"
    assert (await an.get(f"/api/v1/connect/{request}")).status_code == 404


async def test_deny_returns_access_denied_to_the_client(hub: Hub) -> None:
    an = await hub.admin()
    request = await _request(hub)
    answer = query((await an.post(f"/api/v1/connect/{request}/deny")).json()["redirect_to"])
    assert answer == {"error": "access_denied", "state": "st4te"}
    again = await an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "dev-pc"})
    assert again.status_code == 404


async def test_expired_and_unknown_requests(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an = await hub.admin()
    request = await _request(hub)
    clock.advance(timedelta(minutes=11))
    for gone in (request, "dhq_unknown", "x" * 47):
        answer = await an.post(f"/api/v1/connect/{gone}/allow", json={"device_name": "dev-pc"})
        assert answer.status_code == 404, answer.text


async def test_device_name_is_checked_and_the_request_stays_open(hub: Hub) -> None:
    an = await hub.admin()
    request = await _request(hub)
    bad = await an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "Dev PC!"})
    assert bad.status_code == 422 and bad.json()["error"]["details"]["reason"] == "device_name"
    assert (await an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "dev-pc"})).status_code == 200


async def test_a_device_token_cannot_approve_a_request(hub: Hub) -> None:
    """D6: a leaked access token cannot mint a long-lived grant."""
    dev, _ = await hub.device(await hub.admin(), "dev-pc")
    request = await _request(hub)
    for call in (
        dev.get(f"/api/v1/connect/{request}"),
        dev.post(f"/api/v1/connect/{request}/allow", json={"device_name": "evil"}),
        dev.post(f"/api/v1/connect/{request}/deny"),
    ):
        answer = await call
        assert answer.status_code == 403 and answer.json()["error"]["details"]["reason"] == "web_session_required"


async def test_allow_rolls_back_as_a_whole(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    """A4: no device, no grant and an undecided request when a later step fails (D9.2)."""
    an = await hub.admin()
    request = await _request(hub)

    async def broken(*_: object) -> None:
        raise RuntimeError("injected")

    with monkeypatch.context() as patch:
        patch.setattr(TokensService, "grant_for", broken)
        with pytest.raises(RuntimeError):
            await an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "dev-pc"})
    async with hub.app.state.ctx.db.sessions() as session:
        assert await session.scalar(select(func.count()).select_from(Device)) == 0
        assert await session.scalar(select(func.count()).select_from(OAuthGrant)) == 0
        assert await session.scalar(select(OAuthRequest.decided_at)) is None
    assert (await an.post(f"/api/v1/connect/{request}/allow", json={"device_name": "dev-pc"})).status_code == 200


async def test_authorize_refusals_go_back_to_the_client(hub: Hub) -> None:
    http = hub.client()
    client = await client_id(http)
    wrong = await authorize(http, client, Pkce(), resource="https://other.example.com/mcp")
    assert wrong.status_code == 302 and query(wrong.headers["location"])["error"] == "invalid_target"
    plain = await authorize(http, client, Pkce(), code_challenge="short")
    assert query(plain.headers["location"])["error"] == "invalid_request"
    elsewhere = await authorize(http, client, Pkce(), redirect_uri="http://127.0.0.1:1/other")
    assert elsewhere.status_code == 400  # never redirected to an address the client did not register


async def test_authorize_is_rate_limited(hub: Hub) -> None:
    hub.app.state.ctx.rate_limits.authorize = RateLimiter(1, 600)
    http = hub.client()
    client = await client_id(http)
    assert "request=" in (await authorize(http, client, Pkce())).headers["location"]
    limited = await authorize(http, client, Pkce())
    assert query(limited.headers["location"])["error"] == "temporarily_unavailable"
