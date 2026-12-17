"""Client registration and loopback redirect rules, request ids and codes (plan 003 D4.2)."""

import pytest

from app.modules.oauth import domain
from app.shared.errors import InvalidInput


@pytest.mark.parametrize(
    "uri",
    [
        "http://127.0.0.1:53682/callback",
        "http://localhost:8765/",
        "http://[::1]:9000/cb",
        "http://localhost/callback",
    ],
)
def test_loopback_redirects_allowed(uri: str) -> None:
    assert domain.redirect_uri_allowed(uri)


@pytest.mark.parametrize(
    "uri",
    [
        "https://evil.example.com/cb",
        "http://evil.example.com/cb",
        "http://127.0.0.1.evil.com/cb",
        "http://localhost:1/cb#frag",
        "http://user:pw@localhost/cb",
        "javascript:alert(1)",
        "http://localhost:99999/",
        "custom-scheme://cb",
    ],
)
def test_other_redirects_refused(uri: str) -> None:
    assert not domain.redirect_uri_allowed(uri)


def test_registration_defaults_and_refusals() -> None:
    reg = domain.validate_registration(["http://127.0.0.1:5000/cb"], ["authorization_code", "refresh_token"], None)
    assert reg.client_name == domain.DEFAULT_CLIENT_NAME
    with pytest.raises(InvalidInput) as bad_uri:
        domain.validate_registration(["https://x.example.com/cb"], [], "x")
    assert bad_uri.value.details["reason"] == "invalid_redirect_uri"
    with pytest.raises(InvalidInput) as no_uri:
        domain.validate_registration([], [], "x")
    assert no_uri.value.details["reason"] == "invalid_redirect_uri"
    with pytest.raises(InvalidInput) as grant:
        domain.validate_registration(["http://localhost/cb"], ["client_credentials"], "x")
    assert grant.value.details["reason"] == "invalid_client_metadata"
    with pytest.raises(InvalidInput):
        domain.validate_registration(["http://localhost/cb"], [], "n" * 201)
    with pytest.raises(InvalidInput):
        domain.validate_registration([f"http://localhost:{p}/" for p in range(1, 7)], [], "x")


def test_request_ids_and_codes() -> None:
    request, code = domain.new_request_id(), domain.new_code()
    assert request.plain.startswith("dhq_") and domain.request_id_hash(request.plain) == request.hash
    assert code.plain.startswith("dhk_") and domain.code_hash(code.plain) == code.hash
    assert domain.code_hash(request.plain) is None


def test_scope_default() -> None:
    assert domain.scopes_or_default(None) == ["devhub"]
    assert domain.scopes_or_default([]) == ["devhub"]
    assert domain.scopes_or_default(["devhub"]) == ["devhub"]
