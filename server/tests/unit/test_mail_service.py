"""MailService: it only sends, never raises, never waits long, and works with any MailSender (the swap proof)."""

import logging
import time

import pytest

from app.modules.mail.service import MailService
from app.shared.ports import MailMessage, MailSendError

MESSAGE = MailMessage(to="chi@example.com", subject="Hello", text="body")


class FakeSender:
    """Any provider: it needs nothing but `kind` and `send_message` (the port)."""

    kind = "fake"

    def __init__(self, *, error: BaseException | None = None, delay: float = 0.0) -> None:
        self.error, self.delay, self.sent = error, delay, []

    def send_message(self, message: MailMessage, timeout: float) -> str:
        time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        self.sent.append(message)
        return "fake-1"


async def test_no_provider_is_off() -> None:
    service = MailService(None)
    assert not service.enabled
    assert await service.send(MESSAGE) == "off"


async def test_a_sent_mail_reaches_the_sender_and_is_logged_without_the_address(
    caplog: pytest.LogCaptureFixture,
) -> None:
    sender = FakeSender()
    with caplog.at_level(logging.INFO, logger="devhub.mail"):
        assert await MailService(sender).send(MESSAGE) == "sent"
    assert sender.sent == [MESSAGE]
    text = caplog.text + str([r.__dict__.get("fields") for r in caplog.records])
    assert "fake-1" in text and "chi@example.com" not in text and "Hello" not in text


@pytest.mark.parametrize(
    "error",
    [MailSendError(401, "missing_api_key"), MailSendError(None, "network"), RuntimeError("boom"), ValueError("x")],
)
async def test_any_failure_is_failed_and_never_raised(error: BaseException) -> None:
    assert await MailService(FakeSender(error=error)).send(MESSAGE) == "failed"


async def test_the_log_holds_status_and_error_name_only(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="devhub.mail"):
        await MailService(FakeSender(error=MailSendError(403, "validation_error"))).send(MESSAGE)
    fields = caplog.records[0].__dict__["fields"]
    assert fields == {"provider": "fake", "status": 403, "error": "validation_error"}


async def test_a_slow_provider_is_failed_quickly_not_waited_for() -> None:
    started = time.monotonic()
    status = await MailService(FakeSender(delay=1.5), timeout=0.2).send(MESSAGE)
    assert status == "failed"
    assert time.monotonic() - started < 1.0
