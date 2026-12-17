"""Identity rules without I/O: machine token format and hashing, password hashing, session ids."""

import base64
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass

from app.shared.errors import InvalidInput

MACHINE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
TOKEN_FORMAT = re.compile(r"^dh_([0-9a-f]{8})_([A-Za-z0-9_-]{43})$")
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**15, 8, 1


@dataclass(frozen=True, slots=True)
class NewToken:
    plain: str  # shown once, never stored
    prefix: str
    hash: str


def new_machine_token() -> NewToken:
    prefix = secrets.token_hex(4)
    plain = f"dh_{prefix}_{secrets.token_urlsafe(32)}"
    return NewToken(plain=plain, prefix=prefix, hash=sha256_hex(plain))


def parse_token(plain: str) -> str | None:
    """The token's hash when the format is right, else None (no database lookup for garbage)."""
    return sha256_hex(plain) if TOKEN_FORMAT.match(plain) else None


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=64 * 1024 * 1024)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(digest)}"


# A valid hash of a random password: login verifies against it for an unknown email (constant work).
DUMMY_PASSWORD_HASH = (
    f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
)


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        actual = hashlib.scrypt(
            password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), maxmem=64 * 1024 * 1024
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, _unb64(digest))


def validate_password(password: str) -> None:
    from app.shared.errors import InvalidInput

    if len(password) < 12:
        raise InvalidInput("The password needs at least 12 characters.")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def validate_machine_name(name: str) -> str:
    if not MACHINE_NAME.match(name):
        raise InvalidInput("A machine name uses lowercase letters, digits and dashes, e.g. test-pc.")
    return name


MAX_DISPLAY_NAME = 80


def validate_display_name(name: str) -> str:
    """1–80 printable characters, trimmed; shown next to everything the user does."""
    value = name.strip()
    if not value or len(value) > MAX_DISPLAY_NAME or not value.isprintable():
        raise InvalidInput(
            f"A display name has 1 to {MAX_DISPLAY_NAME} characters, e.g. Binh Le.", {"reason": "display_name"}
        )
    return value
