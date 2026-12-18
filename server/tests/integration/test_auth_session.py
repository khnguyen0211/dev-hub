"""`GET /api/v1/auth/session` (plan 003 I27, D4.1) tells signed in from signed out with a
200, so a signed-out public page logs no 401; `GET /me` keeps its 401 for devices."""

from datetime import timedelta

from tests.integration.conftest import Hub
from tests.integration.support_auth import connect

SESSION = "/api/v1/auth/session"


async def test_signed_out_is_a_200_with_no_user(hub: Hub) -> None:
    answer = await hub.client().get(SESSION)
    assert answer.status_code == 200 and answer.json() == {"user": None}
    assert (await hub.client().get("/api/v1/me")).status_code == 401


async def test_signed_in_gives_the_user_and_sign_out_ends_it(hub: Hub) -> None:
    an = await hub.admin()
    user = (await an.get(SESSION)).json()["user"]
    assert (user["name"], user["email"], user["is_admin"], user["device"]) == ("An Tran", "an@example.com", True, None)
    assert (await an.post("/api/v1/auth/logout")).status_code == 204
    assert (await an.get(SESSION)).json() == {"user": None}


async def test_an_ended_or_unknown_session_is_no_user(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an = await hub.admin()
    clock.advance(timedelta(days=hub.app.state.ctx.settings.session_days + 1))
    assert (await an.get(SESSION)).json() == {"user": None}
    stranger = hub.client()
    stranger.cookies.set("devhub_session", "not-a-session")
    assert (await stranger.get(SESSION)).json() == {"user": None}


async def test_a_device_token_is_not_a_web_session(hub: Hub) -> None:
    """It reads the session cookie only; a device asks `GET /me`."""
    _, tokens = await connect(hub, await hub.admin(), "dev-pc")
    assert (await hub.client(tokens["access_token"]).get(SESSION)).json() == {"user": None}


async def test_an_ended_session_clears_its_cookie_and_nothing_is_cached(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an = await hub.admin()
    fresh = await an.get(SESSION)
    assert fresh.headers["cache-control"] == "no-store"
    assert (await an.get("/api/v1/me")).headers["cache-control"] == "no-store"
    clock.advance(timedelta(days=hub.app.state.ctx.settings.session_days + 1))
    ended = await an.get(SESSION)
    cleared = ended.headers.get("set-cookie", "")
    assert cleared.startswith("devhub_session=") and "Max-Age=0" in cleared, cleared
