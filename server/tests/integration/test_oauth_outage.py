"""The database down (plan 003 D7, I33). OAuth routes of the MCP app: 503 `temporarily_unavailable` with
`Retry-After`, never a 500 without a body, and never a 400, which would tell the client its grant is gone. REST: 503
`unavailable` with `Retry-After`."""

import socket
from typing import Any

import httpx
import pytest
from sqlalchemy.exc import OperationalError

from app.modules.devices.service import DevicesService
from app.modules.devices.tokens import TokensService
from app.modules.oauth.service import OAuthService
from tests.integration.conftest import Hub
from tests.integration.support_auth import Pkce, authorize, client_id, connect, refresh, register

DOWN = [
    OperationalError("select 1", {}, ConnectionRefusedError("connection refused")),
    ConnectionRefusedError("connection refused"),  # asyncpg before SQLAlchemy wraps it
    socket.gaierror(11001, "getaddrinfo failed"),  # the database host is gone from the network
]


def _down(error: Exception) -> Any:
    async def fail(*_: Any, **__: Any) -> None:
        raise error

    return fail


def _is_retry_later(answer: Any) -> None:
    assert answer.status_code == 503, answer.text
    assert answer.json()["error"] == "temporarily_unavailable"
    assert int(answer.headers["retry-after"]) > 0
    assert answer.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("error", DOWN, ids=["operational", "refused", "no-host"])
async def test_token_refresh_answers_retry_later(hub: Hub, monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    with monkeypatch.context() as patch:
        patch.setattr(TokensService, "rotate_refresh", _down(error))
        _is_retry_later(await refresh(http, client, tokens["refresh_token"]))
    assert (await refresh(http, client, tokens["refresh_token"])).status_code == 200  # back up: the same token works


async def test_client_lookup_register_and_revoke_answer_retry_later(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    error = DOWN[0]
    with monkeypatch.context() as patch:
        patch.setattr(OAuthService, "get_client", _down(error))
        _is_retry_later(await refresh(http, client, tokens["refresh_token"]))
        _is_retry_later(await http.post("/revoke", data={"client_id": client, "token": tokens["refresh_token"]}))
    with monkeypatch.context() as patch:
        patch.setattr(OAuthService, "register_client", _down(error))
        _is_retry_later(await register(http))


async def test_a_programming_error_stays_a_500(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only an unreachable database is 'try again'; a bug must not hide behind a 503."""
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    plain = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=hub.app, raise_app_exceptions=False), base_url="http://localhost"
    )
    monkeypatch.setattr(TokensService, "rotate_refresh", _down(KeyError("bug")))
    answer = await refresh(plain, client, tokens["refresh_token"])
    assert answer.status_code == 500 and "temporarily_unavailable" not in answer.text


async def test_authorize_with_the_client_lookup_down_is_retry_later(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    http = hub.client()
    client = await client_id(http)
    monkeypatch.setattr(OAuthService, "get_client", _down(DOWN[0]))
    _is_retry_later(await authorize(http, client, Pkce()))


@pytest.mark.parametrize("error", DOWN, ids=["operational", "refused", "no-host"])
async def test_rest_answers_unavailable_with_retry_after(
    hub: Hub, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    """REST shares the same list of 'unreachable' errors (`infra/db.DATABASE_DOWN`)."""
    an = await hub.admin()
    monkeypatch.setattr(DevicesService, "list_mine", _down(error))
    answer = await an.get("/api/v1/me/devices")
    assert answer.status_code == 503 and answer.json()["error"]["code"] == "unavailable"
    assert int(answer.headers["retry-after"]) > 0
