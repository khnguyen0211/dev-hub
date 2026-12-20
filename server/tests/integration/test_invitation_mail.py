"""The invitation e-mail (plan 008): sent after the commit, never able to fail the invitation, never leaking."""

import logging
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from app.config import Settings
from app.infra.logging import JsonFormatter
from app.infra.mail_resend import ResendSender
from app.main import build_context, create_app
from app.modules.mail.service import MailService
from tests.integration.conftest import TEST_DB, Hub
from tests.integration.helpers import P, standard_project
from tests.integration.mail_support import KEY, ResendStub

CHI = "chi@example.com"


@pytest.fixture
async def mail_hub(tmp_path: Path, resend_stub: ResendStub) -> AsyncIterator[Hub]:
    """An app whose mail service talks to the in-process stand-in of Resend (timeout 1 s, so failures are quick)."""
    settings = Settings(database_url=TEST_DB, data_dir=tmp_path, public_url="http://localhost", log_level="WARNING")
    sender = ResendSender(KEY, resend_stub.url, "dev-hub <invite@example.com>", "devhub-server/test")
    app = create_app(build_context(settings, mail=MailService(sender, timeout=1.0)))
    yield Hub(app)
    await app.state.ctx.db.dispose()


async def _owner(hub: Hub, stub: ResendStub):  # type: ignore[no-untyped-def]
    """An Tran, owner of the standard project; the mails its setup sent are forgotten."""
    an, *_ = await standard_project(hub)
    stub.calls.clear()
    return an


async def _invite(owner, email: str = CHI):  # type: ignore[no-untyped-def]
    return await owner.post(f"{P}/invitations", json={"email": email, "role": "member"})


async def test_an_invitation_sends_one_mail_with_the_link_of_the_answer(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    response = await _invite(an)
    assert response.status_code == 201
    created = response.json()
    assert created["mail_status"] == "sent"
    (call,) = resend_stub.calls
    assert call.body["to"] == [CHI] and call.body["reply_to"] == ["an@example.com"]
    assert call.body["from"] == "dev-hub <invite@example.com>"
    assert "An Tran" in call.body["subject"] and "sample-project" in call.body["subject"]
    assert created["link"] in call.body["text"] and created["link"] in call.body["html"]
    assert call.headers["authorization"] == f"Bearer {KEY}"


@pytest.mark.parametrize(
    ("status", "name"), [(500, "application_error"), (401, "missing_api_key"), (403, "validation_error")]
)
async def test_a_refusing_provider_never_fails_the_invitation(
    mail_hub: Hub, resend_stub: ResendStub, status: int, name: str
) -> None:
    an = await _owner(mail_hub, resend_stub)
    resend_stub.status, resend_stub.name = status, name
    response = await _invite(an)
    assert response.status_code == 201
    created = response.json()
    assert created["mail_status"] == "failed" and created["link"].startswith("http://localhost/join/dhi_")
    assert [i["email"] for i in (await an.get(f"{P}/invitations")).json()] == [CHI]


async def test_a_dead_provider_never_fails_the_invitation(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    resend_stub.stop()
    response = await _invite(an)
    assert response.status_code == 201 and response.json()["mail_status"] == "failed"
    assert [i["email"] for i in (await an.get(f"{P}/invitations")).json()] == [CHI]


async def test_a_slow_provider_is_given_up_on_quickly(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    resend_stub.delay = 3.0
    response = await _invite(an)
    assert response.status_code == 201 and response.json()["mail_status"] == "failed"
    assert response.elapsed.total_seconds() < 2.5


async def test_new_link_mails_the_new_link_and_the_old_one_stops(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    first = (await _invite(an)).json()
    renewed = await an.post(f"{P}/invitations/{first['invitation']['id']}/link")
    assert renewed.status_code == 200 and renewed.json()["mail_status"] == "sent"
    assert len(resend_stub.calls) == 2
    new_mail = resend_stub.calls[1].body["text"]
    assert renewed.json()["link"] in new_mail and first["link"] not in new_mail


async def test_new_link_with_a_failing_provider_still_gives_the_link(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    first = (await _invite(an)).json()
    resend_stub.status = 500
    renewed = await an.post(f"{P}/invitations/{first['invitation']['id']}/link")
    assert renewed.status_code == 200 and renewed.json()["mail_status"] == "failed"
    assert renewed.json()["link"] != first["link"]


async def test_without_a_mail_provider_it_is_as_before(hub: Hub, resend_stub: ResendStub) -> None:
    an, *_ = await standard_project(hub)
    response = await _invite(an)
    assert response.status_code == 201 and response.json()["mail_status"] == "off"
    assert resend_stub.calls == []


async def test_a_device_token_still_cannot_invite(mail_hub: Hub, resend_stub: ResendStub) -> None:
    an = await _owner(mail_hub, resend_stub)
    device, _ = await mail_hub.device(an, "dev-pc")
    response = await device.post(f"{P}/invitations", json={"email": CHI, "role": "member"})
    assert response.status_code == 403 and resend_stub.calls == []


async def test_no_key_address_or_link_reaches_a_log_line(
    mail_hub: Hub, resend_stub: ResendStub, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    an = await _owner(mail_hub, resend_stub)
    ok = (await _invite(an)).json()
    resend_stub.status = 500
    failed = (await _invite(an, "dung@example.com")).json()
    text = "\n".join(JsonFormatter().format(r) for r in caplog.records)
    assert "mail sent" in text and "mail not sent" in text
    for secret in (KEY, CHI, "dung@example.com", ok["link"], failed["link"], ok["link"].rsplit("/", 1)[1]):
        assert secret not in text, secret
