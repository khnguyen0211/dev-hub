"""Invitations of a project for users who already have an account (AC-2, FR-2 to FR-5, D5.1)."""

import asyncio
from datetime import timedelta

import pytest

from tests.integration.conftest import Hub
from tests.integration.helpers import P, standard_project

CHI = "chi@example.com"


async def _invite(owner, email: str = CHI, role: str = "member"):  # type: ignore[no-untyped-def]
    return await owner.post(f"{P}/invitations", json={"email": email, "role": role})


async def _one(owner, email: str = CHI, role: str = "member") -> str:  # type: ignore[no-untyped-def]
    response = await _invite(owner, email, role)
    assert response.status_code == 201, response.text
    return str(response.json()["invitation"]["id"])


async def test_invite_shows_the_link_once(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    created = (await _invite(an, " Chi@Example.com ")).json()
    assert created["link"].startswith("http://localhost/join/dhi_")
    assert (created["invitation"]["email"], created["invitation"]["invited_by"]) == (CHI, "An Tran")
    listed = await an.get(f"{P}/invitations")
    assert [i["email"] for i in listed.json()] == [CHI] and "dhi_" not in listed.text


async def test_accept_gives_the_role_once(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    chi = await hub.user(CHI, "Chi Pham")
    invitation = await _one(an, role="owner")
    (mine,) = (await chi.get("/api/v1/me/invitations")).json()
    assert (mine["project"], mine["project_users"], mine["invited_by"], mine["role"]) == (
        "sample-project",
        2,
        "An Tran",
        "owner",
    )
    accepted = await chi.post(f"/api/v1/me/invitations/{invitation}/accept")
    assert accepted.status_code == 200 and accepted.json()["role"] == "owner"
    again = await chi.post(f"/api/v1/me/invitations/{invitation}/accept")
    assert again.status_code == 404 and again.json()["error"]["details"]["reason"] == "invitation_closed"
    assert (await chi.get("/api/v1/me/invitations")).json() == []
    assert (await an.get(f"{P}/invitations")).json() == []


async def test_decline_gives_nothing_and_allows_a_new_invitation(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    chi = await hub.user(CHI, "Chi Pham")
    assert (await chi.post(f"/api/v1/me/invitations/{await _one(an)}/decline")).status_code == 204
    assert (await chi.get(P)).status_code == 404
    await _one(an)


async def test_refusals(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    await _one(an)
    for email, status, reason in (
        ("CHI@example.com", 409, "invitation_pending"),
        ("binh@example.com", 409, "already_in_project"),
    ):
        answer = await _invite(an, email)
        assert (answer.status_code, answer.json()["error"]["details"]["reason"]) == (status, reason)
    assert (await _invite(an, "not-an-email")).status_code == 422
    assert (await _invite(an, "x@example.com", "admin")).status_code == 422
    binh = await hub.sign_in("binh@example.com")
    assert (await _invite(binh, "x@example.com")).status_code == 403


async def test_another_users_invitation_is_not_found(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    invitation = await _one(an)
    binh = await hub.sign_in("binh@example.com")
    for action in ("accept", "decline"):
        assert (await binh.post(f"/api/v1/me/invitations/{invitation}/{action}")).status_code == 404


async def test_withdrawn_and_expired_cannot_be_accepted(hub: Hub, clock) -> None:  # type: ignore[no-untyped-def]
    an, _, _, _, _ = await standard_project(hub)
    chi = await hub.user(CHI, "Chi Pham")
    withdrawn = await _one(an)
    assert (await an.delete(f"{P}/invitations/{withdrawn}")).status_code == 204
    assert (await chi.post(f"/api/v1/me/invitations/{withdrawn}/accept")).status_code == 404
    assert (await an.delete(f"{P}/invitations/{withdrawn}")).status_code == 404
    expired = await _one(an)
    clock.advance(timedelta(days=7, seconds=1))
    assert (await chi.get("/api/v1/me/invitations")).json() == []
    assert (await chi.post(f"/api/v1/me/invitations/{expired}/accept")).status_code == 404
    assert (await an.post(f"{P}/invitations/{expired}/link")).status_code == 200  # 7 more days
    assert (await chi.post(f"/api/v1/me/invitations/{expired}/accept")).status_code == 200


async def test_an_invitation_of_another_project_is_not_found(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    invitation = await _one(an)
    await an.post("/api/v1/projects", json={"name": "other"})
    assert (await an.delete(f"/api/v1/projects/other/invitations/{invitation}")).status_code == 404
    assert (await an.post(f"/api/v1/projects/other/invitations/{invitation}/link")).status_code == 404


@pytest.mark.parametrize("times", [4])
async def test_concurrent_invites_one_wins(hub: Hub, times: int) -> None:
    an, _, _, _, _ = await standard_project(hub)
    answers = await asyncio.gather(*[_invite(an) for _ in range(times)])
    assert sorted(a.status_code for a in answers) == [201] + [409] * (times - 1)
    assert len((await an.get(f"{P}/invitations")).json()) == 1


async def test_deleting_the_project_ends_its_invitations(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    chi = await hub.user(CHI, "Chi Pham")
    await _one(an)
    assert (await an.delete(P, params={"confirm": "sample-project"})).status_code == 204
    assert (await chi.get("/api/v1/me/invitations")).json() == []
