"""Users (plan 003 T5, FR-12, FR-13): the first admin, sign-in, sessions, who am I."""

import pytest
from sqlalchemy import select

from app.modules.users.models import User
from app.services import open_services
from app.shared.errors import Conflict, InvalidInput
from tests.integration.conftest import ADMIN_EMAIL, PASSWORD, Hub


async def test_create_owner_makes_an_admin_once_per_email(hub: Hub) -> None:
    async with open_services(hub.app.state.ctx) as services:
        admin = await services.users.create_admin(" An@Example.com ", PASSWORD, "An Tran")
        assert admin.email == ADMIN_EMAIL and admin.is_admin
    async with open_services(hub.app.state.ctx) as services:
        with pytest.raises(Conflict):
            await services.users.create_admin(ADMIN_EMAIL, PASSWORD, "Other")
    async with hub.app.state.ctx.db.sessions() as session:
        assert (await session.scalars(select(User.email))).all() == [ADMIN_EMAIL]


async def test_create_owner_checks_the_password_and_email(hub: Hub) -> None:
    async with open_services(hub.app.state.ctx) as services:
        for email, password in (("an@example.com", "short"), ("not-an-email", PASSWORD)):
            with pytest.raises(InvalidInput):
                await services.users.create_admin(email, password, "An")


async def test_every_user_signs_in_and_reads_who_they_are(hub: Hub) -> None:
    an = await hub.admin()
    binh = await hub.user("binh@example.com", "Binh Le")
    mine, theirs = (await an.get("/api/v1/me")).json(), (await binh.get("/api/v1/me")).json()
    assert (mine["name"], mine["is_admin"], mine["device"]) == ("An Tran", True, None)
    assert (theirs["name"], theirs["email"], theirs["is_admin"]) == ("Binh Le", "binh@example.com", False)
    device, _ = await hub.device(binh, "test-pc")
    assert (await device.get("/api/v1/me")).json()["device"]["name"] == "test-pc"


async def test_sign_out_ends_the_session(hub: Hub) -> None:
    an = await hub.admin()
    cookie = dict(an.cookies)
    assert (await an.post("/api/v1/auth/logout")).status_code == 204
    copied = hub.client()
    copied.cookies.update(cookie)
    assert (await copied.get("/api/v1/me")).status_code == 401
