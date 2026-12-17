"""Invitation rules without I/O: the link token, e-mail shape, expiry and the state shown (D3, FR-2…FR-5)."""

import re
from datetime import datetime, timedelta
from typing import Literal

from app.shared.errors import InvalidInput
from app.shared.secret_tokens import NewSecret, hash_if_valid, new_secret, secret_format

INVITATION_TTL = timedelta(days=7)  # from the newest link (owner, requirements §9.1)
LINK_FORMAT = secret_format("dhi")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_EMAIL = 320
LinkState = Literal["open", "expired", "closed"]


def new_link_token() -> NewSecret:
    return new_secret("dhi")


def link_token_hash(plain: str) -> str | None:
    return hash_if_valid(plain, LINK_FORMAT)


def normalize_email(email: str) -> str:
    value = email.strip().lower()
    if len(value) > MAX_EMAIL or not EMAIL.match(value):
        raise InvalidInput("Type an e-mail address such as binh@example.com.", {"reason": "email"})
    return value


def state_of(state: str, expires_at: datetime, now: datetime) -> LinkState:
    """`open` while pending and not expired; `expired` when pending past its expiry; else `closed`."""
    if state != "pending":
        return "closed"
    return "open" if now < expires_at else "expired"
