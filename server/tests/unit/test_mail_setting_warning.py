"""A wrong mail setting is reported on the JSON log of a real start (create_app), naming the setting (D5.4)."""

import json
import logging

import pytest

from app.config import get_settings
from app.main import create_app


@pytest.fixture
def root_handlers():  # type: ignore[no-untyped-def]
    root = logging.getLogger()
    saved, level = root.handlers[:], root.level
    yield
    root.handlers[:] = saved
    root.setLevel(level)
    get_settings.cache_clear()


def test_the_warning_names_the_wrong_setting_in_the_json_log(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], root_handlers: None
) -> None:
    monkeypatch.setenv("DEVHUB_DATABASE_URL", "postgresql+asyncpg://x:y@127.0.0.1:1/z")
    monkeypatch.setenv("DEVHUB_MAIL_PROVIDER", "resend")
    monkeypatch.setenv("DEVHUB_MAIL_FROM", "dev-hub <invite@example.com>")
    monkeypatch.setenv("DEVHUB_RESEND_API_KEY", "nope")
    get_settings.cache_clear()
    create_app()
    lines = [json.loads(line) for line in capsys.readouterr().err.splitlines() if line.startswith("{")]
    warning = next(line for line in lines if line["message"] == "mail is off: wrong setting")
    assert warning["setting"] == "resend_api_key" and warning["level"] == "WARNING"
    assert "nope" not in json.dumps(lines)
