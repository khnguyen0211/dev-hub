"""Which database errors mean "try again" (plan 003 D7, review of G5): real asyncpg errors from a connection the
server lost become 503 with `Retry-After`; an error the database answered (disk full, deadlock, a bug) stays a 500,
so it is never hidden behind "try again"."""

from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.modules.devices.service import DevicesService
from app.modules.devices.tokens import TokensService
from tests.integration.conftest import Hub
from tests.integration.support_auth import connect, refresh


async def _killed_by_itself(self: TokensService, *_: Any) -> None:
    await self.session.execute(text("select pg_terminate_backend(pg_backend_pid())"))


async def _killed_between_statements(self: TokensService, *_: Any) -> None:
    """The restart case: the connection dies after the request began, before its next statement."""
    pid = (await self.session.execute(text("select pg_backend_pid()"))).scalar()
    async with self.ctx.db.engine.connect() as other:
        await other.execute(text(f"select pg_terminate_backend({int(pid)})"))  # type: ignore[arg-type]
    await self.session.execute(text("select 1"))


@pytest.mark.parametrize("kill", [_killed_by_itself, _killed_between_statements], ids=["self", "between"])
async def test_a_lost_connection_is_retry_later(hub: Hub, monkeypatch: pytest.MonkeyPatch, kill: Any) -> None:
    http = hub.client()
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    with monkeypatch.context() as patch:
        patch.setattr(TokensService, "rotate_refresh", kill)
        answer = await refresh(http, client, tokens["refresh_token"])
    assert answer.status_code == 503 and answer.json()["error"] == "temporarily_unavailable", answer.text
    assert (await refresh(http, client, tokens["refresh_token"])).status_code == 200


class _Answered(Exception):
    """What asyncpg raises when the database answered with an error (`sqlstate` set)."""

    def __init__(self, sqlstate: str) -> None:
        super().__init__(sqlstate)
        self.sqlstate = sqlstate


def _answered(sqlstate: str) -> Any:
    async def fail(*_: Any, **__: Any) -> None:
        raise OperationalError("insert", {}, _Answered(sqlstate))

    return fail


@pytest.mark.parametrize("sqlstate", ["53100", "40P01", "28P01"], ids=["disk-full", "deadlock", "bad-password"])
async def test_an_error_the_database_answered_stays_a_500(
    hub: Hub, monkeypatch: pytest.MonkeyPatch, sqlstate: str
) -> None:
    client, tokens = await connect(hub, await hub.admin(), "dev-pc")
    an = await hub.sign_in("an@example.com")
    plain = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=hub.app, raise_app_exceptions=False), base_url="http://localhost"
    )
    an_plain = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=hub.app, raise_app_exceptions=False),
        base_url="http://localhost",
        cookies=an.cookies,
    )
    monkeypatch.setattr(TokensService, "rotate_refresh", _answered(sqlstate))
    monkeypatch.setattr(DevicesService, "list_mine", _answered(sqlstate))
    token = await refresh(plain, client, tokens["refresh_token"])
    assert token.status_code == 500 and "temporarily_unavailable" not in token.text
    rest = await an_plain.get("/api/v1/me/devices")
    assert rest.status_code == 500 and rest.json()["error"]["code"] == "internal"


async def test_mcp_with_the_database_down_is_retry_later(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    """The bearer check of `/mcp` runs in the SDK's middleware, outside the routes' error handlers."""
    _, tokens = await connect(hub, await hub.admin(), "dev-pc")
    monkeypatch.setattr(TokensService, "load_access", _killed_by_itself)
    answer = await hub.client(tokens["access_token"]).post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert answer.status_code == 503 and int(answer.headers["retry-after"]) > 0, answer.text
