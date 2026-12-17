"""Joining from an invitation link without an account (AC-2, S3, D5.2)."""

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.infra.rate_limit import RateLimiter
from app.modules.projects.project_users import ProjectUsersService
from app.modules.users.models import User, UserSession
from tests.integration.conftest import PASSWORD, Hub
from tests.integration.helpers import P, standard_project

CHI = "chi@example.com"
ME = {"display_name": "Chi Pham", "password": PASSWORD}


async def _link(owner, email: str = CHI) -> str:  # type: ignore[no-untyped-def]
    response = await owner.post(f"{P}/invitations", json={"email": email, "role": "member"})
    assert response.status_code == 201, response.text
    return "/api/v1/join/" + str(response.json()["link"]).rsplit("/", 1)[-1]


async def test_preview_then_join_signs_in_with_the_role(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    link, visitor = await _link(an), hub.client()
    view = (await visitor.get(link)).json()
    assert (view["project"], view["invited_by"], view["email"], view["role"]) == (
        "sample-project",
        "An Tran",
        CHI,
        "member",
    )
    assert (view["state"], view["has_user"]) == ("open", False)
    joined = await visitor.post(link, json=ME)
    assert joined.status_code == 200, joined.text
    assert (joined.json()["name"], joined.json()["email"], joined.json()["is_admin"]) == ("Chi Pham", CHI, False)
    assert (await visitor.get(P)).json()["role"] == "member"  # the cookie of the answer works
    assert (await hub.sign_in(CHI)).cookies  # and so does the password
    assert (await hub.client().get(link)).json()["state"] == "closed"


async def test_link_states(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an, _, _, _, _ = await standard_project(hub)
    old = await _link(an)
    (invitation,) = (await an.get(f"{P}/invitations")).json()
    renewed = (await an.post(f"{P}/invitations/{invitation['id']}/link")).json()["link"]
    visitor = hub.client()
    for dead in (old, "/api/v1/join/dhi_unknown", "/api/v1/join/x"):
        assert (await visitor.get(dead)).status_code == 404, dead
        assert (await visitor.post(dead, json=ME)).status_code == 404, dead
    current = "/api/v1/join/" + renewed.rsplit("/", 1)[-1]
    clock.advance(timedelta(days=8))
    assert (await visitor.get(current)).json()["state"] == "expired"
    late = await visitor.post(current, json=ME)
    assert late.status_code == 409 and late.json()["error"]["details"]["reason"] == "invitation_closed"


async def test_an_existing_user_signs_in_instead(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    await hub.user(CHI, "Chi Pham")
    link, visitor = await _link(an), hub.client()
    assert (await visitor.get(link)).json()["has_user"] is True
    answer = await visitor.post(link, json=ME)
    assert answer.status_code == 409 and answer.json()["error"]["details"]["reason"] == "has_account"


async def test_bad_name_or_password_leaves_the_link_open(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    link, visitor = await _link(an), hub.client()
    for bad in ({"password": "short"}, {"display_name": "  "}, {"display_name": "n" * 81}):
        assert (await visitor.post(link, json=ME | bad)).status_code == 422, bad
    assert (await visitor.post(link, json=ME)).status_code == 200


async def test_decline_by_link(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    link, visitor = await _link(an), hub.client()
    assert (await visitor.post(f"{link}/decline")).status_code == 204
    assert (await visitor.post(f"{link}/decline")).status_code == 404
    assert (await visitor.post(link, json=ME)).status_code == 409
    entry = (await an.get(f"{P}/activity")).json()["entries"][0]
    assert (entry["action"], entry["actor"], entry["via_device"]) == ("decline_invitation", CHI, False)


async def test_join_is_rate_limited(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    hub.app.state.ctx.rate_limits.join = RateLimiter(2, 600)
    link, visitor = await _link(an), hub.client()
    bad = ME | {"password": "short"}
    assert [(await visitor.post(link, json=bad)).status_code for _ in range(3)] == [422, 422, 429]


async def test_concurrent_join_one_user(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    link = await _link(an)
    answers = await asyncio.gather(*[hub.client().post(link, json=ME) for _ in range(3)])
    assert sorted(a.status_code for a in answers) == [200, 409, 409], [a.text for a in answers]
    async with hub.app.state.ctx.db.sessions() as session:
        assert await session.scalar(select(func.count()).select_from(User).where(User.email == CHI)) == 1


async def test_join_rolls_back_as_a_whole(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    """A4: a failure after `create_user` leaves no user, no session and the invitation open (D9.2)."""
    an, _, _, _, _ = await standard_project(hub)
    link, visitor = await _link(an), hub.client()

    async def counts() -> tuple[int | None, int | None]:
        async with hub.app.state.ctx.db.sessions() as session:
            return (
                await session.scalar(select(func.count()).select_from(User)),
                await session.scalar(select(func.count()).select_from(UserSession)),
            )

    before = await counts()

    async def broken(*_: object) -> bool:
        raise RuntimeError("injected")

    with monkeypatch.context() as patch:
        patch.setattr(ProjectUsersService, "add", broken)
        with pytest.raises(RuntimeError):
            await visitor.post(link, json=ME)
    assert await counts() == before
    assert (await visitor.get(link)).json()["state"] == "open"
    assert (await visitor.post(link, json=ME)).status_code == 200
