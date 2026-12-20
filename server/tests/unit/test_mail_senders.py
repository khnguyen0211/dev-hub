"""The factory: which provider a setting names, and that a wrong setting turns mail off instead of failing."""

import logging

import pytest

from app.config import Settings
from app.infra.mail_resend import ResendSender
from app.infra.mail_senders import PROVIDERS, build_mail_sender
from app.shared.ports import MailMessage

KEY = "re_TestKeyNotReal_0123456789abcdef"
GOOD = {"mail_provider": "resend", "mail_from": "dev-hub <invite@example.com>", "resend_api_key": KEY}


def settings(**values: object) -> Settings:
    return Settings(database_url="postgresql+asyncpg://x/y", **values)  # type: ignore[arg-type]


def test_no_provider_is_off_and_quiet(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="devhub.mail"):
        assert build_mail_sender(settings()) is None
    assert caplog.records == []


def test_resend_is_built_from_its_settings() -> None:
    sender = build_mail_sender(settings(**GOOD))
    assert isinstance(sender, ResendSender)
    assert sender.kind == "resend"


def test_the_provider_name_ignores_case_and_spaces() -> None:
    assert isinstance(build_mail_sender(settings(**{**GOOD, "mail_provider": " Resend "})), ResendSender)


@pytest.mark.parametrize(
    ("values", "setting"),
    [
        ({"mail_provider": "gmail"}, "mail_provider"),
        ({"mail_provider": "resend,smtp"}, "mail_provider"),  # a chain is a later plan
        ({"resend_api_key": ""}, "resend_api_key"),
        ({"resend_api_key": "not-a-key"}, "resend_api_key"),
        ({"mail_from": ""}, "mail_from"),
        ({"resend_api_url": "http://api.resend.com"}, "resend_api_url"),
    ],
)
def test_a_wrong_setting_turns_mail_off_and_names_itself(
    caplog: pytest.LogCaptureFixture, values: dict[str, str], setting: str
) -> None:
    with caplog.at_level(logging.WARNING, logger="devhub.mail"):
        assert build_mail_sender(settings(**{**GOOD, **values})) is None
    assert caplog.records[0].__dict__["fields"] == {"setting": setting}
    assert KEY not in caplog.text


def test_a_second_provider_is_a_file_and_a_line() -> None:
    """The swap proof of the factory: a provider that implements the port is built by name, no other code changes."""

    class Other:
        kind = "other"

        def send_message(self, message: MailMessage, timeout: float) -> str:
            return "other-1"

    PROVIDERS["other"] = lambda _settings: Other()
    try:
        assert build_mail_sender(settings(mail_provider="other")).kind == "other"  # type: ignore[union-attr]
    finally:
        del PROVIDERS["other"]
