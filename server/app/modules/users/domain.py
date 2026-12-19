"""User rules without I/O: passwords, display names, web session ids, the user reference other modules get."""

import base64
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from uuid import UUID

from app.shared.actor import UserActor
from app.shared.errors import InvalidInput
from app.shared.secret_tokens import sha256_hex

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**15, 8, 1
MIN_PASSWORD = 12
MAX_DISPLAY_NAME = 80
EMAIL = re.compile(r"^[^@\s\x00-\x1f]+@[^@\s\x00-\x1f]+\.[^@\s\x00-\x1f]+$")
MAX_EMAIL = 320

__all__ = ["UserRef", "sha256_hex"]


@dataclass(frozen=True, slots=True)
class UserRef:
    """What another module may know of a user (never the password hash)."""

    id: UUID
    workspace_id: UUID
    email: str
    name: str
    is_admin: bool

    def acting(self, device_id: UUID | None = None, device_name: str | None = None) -> UserActor:
        """This user as the caller: from a device, or (no device) from a web session."""
        return UserActor(self.id, self.workspace_id, self.name, self.email, self.is_admin, device_id, device_name)


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=64 * 1024 * 1024)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(digest)}"


# A valid hash of a random password: sign-in verifies against it for an unknown email (constant work).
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
    if len(password) < MIN_PASSWORD:
        raise InvalidInput(
            f"The password has fewer than {MIN_PASSWORD} characters.",
            fix=f"Choose a password of at least {MIN_PASSWORD} characters.",
            details={"reason": "password"},
        )


def validate_display_name(name: str) -> str:
    """1–80 printable characters, trimmed; shown next to everything the user does."""
    value = name.strip()
    if not value or len(value) > MAX_DISPLAY_NAME or not value.isprintable():
        raise InvalidInput(
            f"A display name has 1 to {MAX_DISPLAY_NAME} printable characters.",
            fix="Type a name such as Binh Le.",
            details={"reason": "display_name"},
        )
    return value


def normalize_email(email: str) -> str:
    value = email.strip().lower()
    if len(value) > MAX_EMAIL or not EMAIL.match(value):
        raise InvalidInput(
            f"{value!r} is not an e-mail address.",
            fix="Type an e-mail address such as an@example.com.",
            details={"reason": "email"},
        )
    return value


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
