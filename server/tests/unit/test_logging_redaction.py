"""The log filter hides every secret of the server: device tokens, bearer values, links, and the mail provider's key."""

from app.infra.logging import redact, redact_path

MAIL_KEY = "re_AbCdEf123456_ghIJKLmnopqrstu"  # shaped like a key, not one


def test_mail_key_is_redacted_in_any_text() -> None:
    line = f"POST failed with key {MAIL_KEY} and Authorization: Bearer {MAIL_KEY}"
    out = redact(line)
    assert MAIL_KEY not in out
    assert "re_[redacted]" in out


def test_short_words_that_start_with_re_are_left_alone() -> None:
    assert redact("re_run the build, re_try later") == "re_run the build, re_try later"


def test_device_tokens_and_join_links_are_still_redacted() -> None:
    assert "dha_" in redact("token dha_" + "A" * 30) and "A" * 30 not in redact("token dha_" + "A" * 30)
    assert redact_path("/join/dhi_secretsecretsecretsecret") == "/join/[redacted]"
