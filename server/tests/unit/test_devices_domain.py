"""Device names, token formats and the client name hint (plan 003 D3, D5.4)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.devices import domain
from app.shared.errors import InvalidInput


def test_device_names() -> None:
    assert domain.validate_device_name(" dev-pc ") == "dev-pc"
    for bad in ("", "Dev-PC", "-pc", "a" * 64, "dev pc", "dev_pc"):
        with pytest.raises(InvalidInput):
            domain.validate_device_name(bad)


def test_tokens_round_trip_and_reject_garbage() -> None:
    access, refresh = domain.new_access_token(), domain.new_refresh_token()
    assert access.plain.startswith(f"dha_{access.prefix}_") and len(access.prefix) == 8
    assert domain.access_token_hash(access.plain) == access.hash
    assert domain.refresh_token_hash(refresh.plain) == refresh.hash
    assert domain.access_token_hash(refresh.plain) is None  # a refresh token is not an access token
    assert domain.access_token_hash("dh_12345678_" + "a" * 43) is None  # the plan 001 machine token
    assert domain.access_token_hash("garbage") is None


@pytest.mark.parametrize(
    ("client", "hint"),
    [
        ("devhub CLI (dev-pc)", "dev-pc"),
        ("devhub CLI (Test-Rig-1)", "test-rig-1"),
        ("Claude Code", None),
        ("x (has space)", None),
        (None, None),
        ("devhub CLI (dev-pc) extra", None),
        ("Claude Code (dev-hub)", None),  # Claude Code puts the MCP server's name there, not the computer's
        ("Some App (dev-pc)", None),  # only the devhub CLI names the computer
    ],
)
def test_device_hint(client: str | None, hint: str | None) -> None:
    assert domain.device_hint(client) == hint


def test_refresh_token_is_reused_once_within_a_minute() -> None:
    used = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
    soon, late = used + timedelta(seconds=59), used + timedelta(seconds=60)
    assert domain.refresh_use(None, None, soon) == "first"
    assert domain.refresh_use(used, None, soon) == "grace"
    assert domain.refresh_use(used, soon, soon) == "reused"
    assert domain.refresh_use(used, None, late) == "reused"
