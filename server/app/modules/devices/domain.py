"""Device rules without I/O: names, device token formats and lifetimes, the name hint of a client (D3, D5.4)."""

import re
from datetime import datetime, timedelta
from typing import Literal

from app.shared.errors import InvalidInput
from app.shared.secret_tokens import NewSecret, hash_if_valid, new_secret, secret_format

DEVICE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
ACCESS_TTL = timedelta(hours=1)
REFRESH_TTL = timedelta(days=30)  # from issue; each use issues a new one
REFRESH_GRACE = timedelta(seconds=60)  # one reuse of a rotated refresh token (owner, requirements §9.8)
DEAD_TOKEN_KEPT = timedelta(days=7)
TOUCH_EVERY = timedelta(minutes=1)  # last_used_at written at most once a minute per device
ACCESS_FORMAT = secret_format("dha", with_prefix=True)
REFRESH_FORMAT = secret_format("dhr", with_prefix=True)
# Only the devhub CLI puts the computer's name in its client name; Claude Code registers "Claude Code (<MCP server
# name>)", whose parentheses hold the server, not the computer (owner's local test, plan 003 I40).
CLI_CLIENT = re.compile(r"^devhub CLI \(([^()]+)\)$")


def validate_device_name(name: str) -> str:
    name = name.strip()
    if not DEVICE_NAME.match(name):
        raise InvalidInput(
            f"{name!r} is not a device name: it uses lowercase letters, digits and dashes only.",
            fix="Use a name such as dev-pc or test-rig-1.",
            details={"reason": "device_name"},
        )
    return name


def new_access_token() -> NewSecret:
    return new_secret("dha", with_prefix=True)


def new_refresh_token() -> NewSecret:
    return new_secret("dhr", with_prefix=True)


def access_token_hash(plain: str) -> str | None:
    return hash_if_valid(plain, ACCESS_FORMAT)


def refresh_token_hash(plain: str) -> str | None:
    return hash_if_valid(plain, REFRESH_FORMAT)


def refresh_use(
    used_at: datetime | None, grace_used_at: datetime | None, now: datetime
) -> Literal["first", "grace", "reused"]:
    """What presenting a refresh token means: its first use, the one allowed reuse, or a stolen token."""
    if used_at is None:
        return "first"
    return "grace" if grace_used_at is None and now - used_at < REFRESH_GRACE else "reused"


def device_hint(client_name: str | None) -> str | None:
    """`dev-pc` from a client registered as `devhub CLI (dev-pc)`; None when the name carries no valid device."""
    match = CLI_CLIENT.match(client_name or "")
    if not match:
        return None
    candidate = match.group(1).strip().lower()
    return candidate if DEVICE_NAME.match(candidate) else None
