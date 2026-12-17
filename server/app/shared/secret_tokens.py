"""Random secrets with a recognisable prefix, and their stored form (SHA-256 hex). Pure, no I/O.

Every secret dev-hub hands out (device tokens, codes, connect requests, invitation links) is 256-bit, stored only
as its hash and checked for its format before any lookup, so garbage never reaches the database. The prefixes
(`dha_`, `dhr_`, `dhk_`, `dhq_`, `dhi_`) are what the log redaction recognises (app/infra/logging.py).
"""

import hashlib
import re
import secrets
from dataclasses import dataclass

BODY = r"[A-Za-z0-9_-]{43}"  # secrets.token_urlsafe(32)


@dataclass(frozen=True, slots=True)
class NewSecret:
    plain: str  # shown once, never stored
    prefix: str  # first 8 hex characters for display ("" when the format has none)
    hash: str


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def new_secret(kind: str, *, with_prefix: bool = False) -> NewSecret:
    """`dha_1f2e3d4c_<43>` with a display prefix, else `dhk_<43>`."""
    prefix = secrets.token_hex(4) if with_prefix else ""
    plain = f"{kind}_{prefix}_{secrets.token_urlsafe(32)}" if with_prefix else f"{kind}_{secrets.token_urlsafe(32)}"
    return NewSecret(plain=plain, prefix=prefix, hash=sha256_hex(plain))


def secret_format(kind: str, *, with_prefix: bool = False) -> re.Pattern[str]:
    return re.compile(rf"^{kind}_[0-9a-f]{{8}}_{BODY}$" if with_prefix else rf"^{kind}_{BODY}$")


def hash_if_valid(plain: str, pattern: re.Pattern[str]) -> str | None:
    """The secret's hash when its format is right, else None (no lookup for garbage)."""
    return sha256_hex(plain) if pattern.match(plain) else None
