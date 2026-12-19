"""OAuth rules without I/O: client registration, loopback redirect URIs, request ids and codes (D4.2, D10.13).

Every client is a public client (`token_endpoint_auth_method: none`); PKCE protects the code. Redirect URIs are
plain http on the loopback interface only (owner, requirements §9.4), so a code can only reach a program on the
user's own computer.
"""

import re
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from app.shared.errors import InvalidInput
from app.shared.secret_tokens import NewSecret, hash_if_valid, new_secret, secret_format

SCOPE = "devhub"
REQUEST_TTL = timedelta(minutes=10)
CODE_TTL = timedelta(minutes=2)
UNUSED_CLIENT_TTL = timedelta(hours=24)
IDLE_CLIENT_TTL = timedelta(days=30)
MAX_REDIRECT_URIS = 5
MAX_CLIENT_NAME = 200
MAX_URI = 2000
MAX_STATE = 2000
CODE_CHALLENGE = re.compile(r"^[A-Za-z0-9_-]{43}$")  # base64url of a SHA-256 (PKCE S256)
DEFAULT_CLIENT_NAME = "MCP client"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
GRANT_TYPES = {"authorization_code", "refresh_token"}
REQUEST_FORMAT = secret_format("dhq")
CODE_FORMAT = secret_format("dhk")


@dataclass(frozen=True, slots=True)
class Registration:
    client_name: str
    redirect_uris: list[str]


def _refused(reason: str, cause: str, fix: str) -> InvalidInput:
    return InvalidInput(cause, fix=fix, details={"reason": reason})


def redirect_uri_allowed(uri: str) -> bool:
    if len(uri) > MAX_URI:
        return False
    try:
        parts = urlsplit(uri)
        host = parts.hostname
        parts.port  # noqa: B018 - raises ValueError on a bad port
    except ValueError:
        return False
    return (
        parts.scheme == "http"
        and host in LOOPBACK_HOSTS
        and not parts.fragment
        and parts.username is None
        and parts.password is None
    )


def validate_registration(redirect_uris: list[str], grant_types: list[str], client_name: str | None) -> Registration:
    """The stored registration, or InvalidInput with details.reason invalid_redirect_uri / invalid_client_metadata."""
    if not redirect_uris or len(redirect_uris) > MAX_REDIRECT_URIS:
        raise _refused(
            "invalid_redirect_uri",
            f"A client registers 1 to {MAX_REDIRECT_URIS} redirect URIs.",
            "Register fewer redirect URIs.",
        )
    for uri in redirect_uris:
        if not redirect_uri_allowed(uri):
            raise _refused(
                "invalid_redirect_uri",
                f"Redirect URI {uri!r} is not allowed: only loopback addresses are.",
                "Use http on 127.0.0.1, localhost or [::1].",
            )
    if not set(grant_types) <= GRANT_TYPES:
        raise _refused(
            "invalid_client_metadata",
            "Only the authorization_code and refresh_token grants are offered.",
            "Register with grant_types authorization_code and refresh_token.",
        )
    name = "".join(ch for ch in (client_name or "") if ch.isprintable()).strip() or DEFAULT_CLIENT_NAME
    if len(name) > MAX_CLIENT_NAME:
        raise _refused(
            "invalid_client_metadata",
            f"The client name has more than {MAX_CLIENT_NAME} characters.",
            "Register with a shorter client_name.",
        )
    return Registration(client_name=name, redirect_uris=list(redirect_uris))


def is_client_id(value: str) -> bool:
    """The SDK mints client ids as UUIDs; anything else is unknown without a lookup."""
    try:
        return str(UUID(value)) == value
    except ValueError:
        return False


def validate_authorization(code_challenge: str, state: str | None) -> None:
    if not CODE_CHALLENGE.match(code_challenge):
        raise _refused(
            "invalid_request",
            "code_challenge is not a base64url SHA-256 of a verifier.",
            "Send the S256 code_challenge of your PKCE verifier.",
        )
    if state is not None and (len(state) > MAX_STATE or "\x00" in state):
        raise _refused("invalid_request", f"state is longer than {MAX_STATE} characters.", "Send a shorter state.")


def with_query(uri: str, **params: str | None) -> str:
    """The redirect URI with the answer's parameters added to its own query; None leaves one out."""
    parts = urlsplit(uri)
    query = parse_qsl(parts.query, keep_blank_values=True) + [(k, v) for k, v in params.items() if v is not None]
    return urlunsplit(parts._replace(query=urlencode(query)))


def new_request_id() -> NewSecret:
    return new_secret("dhq")


def request_id_hash(plain: str) -> str | None:
    return hash_if_valid(plain, REQUEST_FORMAT)


def new_code() -> NewSecret:
    return new_secret("dhk")


def code_hash(plain: str) -> str | None:
    return hash_if_valid(plain, CODE_FORMAT)


def scopes_or_default(requested: list[str] | None) -> list[str]:
    """No scope requested → the one scope dev-hub has, so `/mcp` (required_scopes devhub) accepts the token."""
    return list(requested) if requested else [SCOPE]
