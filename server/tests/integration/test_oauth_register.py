"""OAuth metadata and client registration (plan 003 AC-3, D4.2 Registration), through the SDK's handlers."""

import pytest

from app.infra.rate_limit import RateLimiter
from tests.integration.conftest import Hub
from tests.integration.support_auth import REDIRECT, Pkce, authorize, register


async def test_metadata_describes_the_server(hub: Hub) -> None:
    http = hub.client()
    resource = (await http.get("/.well-known/oauth-protected-resource/mcp")).json()
    assert resource["resource"] == "http://localhost/mcp"
    assert [s.rstrip("/") for s in resource["authorization_servers"]] == ["http://localhost"]
    server = (await http.get("/.well-known/oauth-authorization-server")).json()
    assert server["issuer"].rstrip("/") == "http://localhost"
    for name in ("authorization", "token", "registration", "revocation"):
        path = {"authorization": "authorize", "registration": "register", "revocation": "revoke"}.get(name, name)
        assert server[f"{name}_endpoint"] == f"http://localhost/{path}"
    assert server["code_challenge_methods_supported"] == ["S256"]


@pytest.mark.parametrize("method", [None, "none", "client_secret_post", "client_secret_basic"])
@pytest.mark.parametrize("scope", [None, "devhub"])
async def test_every_client_is_registered_as_public(hub: Hub, method: str | None, scope: str | None) -> None:
    """D10.13: pins that the SDK answers the object `register_client` changed."""
    response = await register(hub.client(), token_endpoint_auth_method=method, scope=scope)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_endpoint_auth_method"] == "none"
    assert not body.get("client_secret") and not body.get("client_secret_expires_at")
    assert body["redirect_uris"] == [REDIRECT] and body["scope"] == "devhub"


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"redirect_uris": ["https://evil.example.com/cb"]}, "invalid_redirect_uri"),
        ({"redirect_uris": [f"http://localhost:{port}/" for port in range(1, 8)]}, "invalid_redirect_uri"),
        ({"client_name": "n" * 201}, "invalid_client_metadata"),
        ({"grant_types": ["authorization_code", "client_credentials"]}, "invalid_client_metadata"),
        ({"scope": "admin"}, "invalid_client_metadata"),
    ],
)
async def test_registration_refusals(hub: Hub, changes: dict[str, object], error: str) -> None:
    response = await register(hub.client(), **changes)
    assert response.status_code == 400, response.text
    assert response.json()["error"] == error


async def test_registration_is_rate_limited_per_address(hub: Hub) -> None:
    hub.app.state.ctx.rate_limits.register = RateLimiter(2, 3600)
    http = hub.client()
    assert [(await register(http)).status_code for _ in range(3)] == [201, 201, 400]
    elsewhere = await http.post(
        "/register",
        json={"redirect_uris": [REDIRECT], "client_name": "x"},
        headers={"X-Forwarded-For": "1.2.3.4, 198.51.100.7"},
    )
    assert elsewhere.status_code == 201


async def test_unknown_client_ids_never_reach_the_connect_page(hub: Hub) -> None:
    for unknown in ("nope", "0e3cdd0b-8a3f-4c0e-9d65-0d7f7a5d9b11", "a\x00b"):
        response = await authorize(hub.client(), unknown, Pkce())
        assert response.status_code == 400, response.text
        assert response.json()["error"] == "invalid_request"
