"""Connects a device the way Claude Code does (plan 003 D9.1): register, authorize, allow on the web, code, tokens.

Goes through the SDK's real handlers in the process, so every test that uses a device also covers the flow.
"""

import base64
import hashlib
import secrets
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlsplit

import httpx

if TYPE_CHECKING:
    from tests.integration.conftest import Hub

REDIRECT = "http://127.0.0.1:53682/callback"
# The shape of a registration body a desktop MCP client sends: no auth method and no scope is also valid (AC-3).
REGISTRATION: dict[str, Any] = {
    "client_name": "Claude Code (dev-hub)",
    "redirect_uris": [REDIRECT],
    "grant_types": ["authorization_code", "refresh_token"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none",
}


@dataclass
class Pkce:
    verifier: str = field(default_factory=lambda: secrets.token_urlsafe(48))

    @property
    def challenge(self) -> str:
        return base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).decode().rstrip("=")


async def register(http: httpx.AsyncClient, **changes: Any) -> httpx.Response:
    body = {k: v for k, v in (REGISTRATION | changes).items() if v is not None}
    return await http.post("/register", json=body)


async def client_id(http: httpx.AsyncClient, **changes: Any) -> str:
    response = await register(http, **changes)
    assert response.status_code == 201, response.text
    return str(response.json()["client_id"])


async def authorize(http: httpx.AsyncClient, client: str, pkce: Pkce, **changes: Any) -> httpx.Response:
    params = {
        "response_type": "code",
        "client_id": client,
        "redirect_uri": REDIRECT,
        "code_challenge": pkce.challenge,
        "code_challenge_method": "S256",
        "state": "st4te",
        "resource": "http://localhost/mcp",
    } | changes
    return await http.get("/authorize", params={k: v for k, v in params.items() if v is not None})


def query(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


async def request_id(http: httpx.AsyncClient, client: str, pkce: Pkce, **changes: Any) -> str:
    """Starts an authorization and follows it to the connect page."""
    response = await authorize(http, client, pkce, **changes)
    assert response.status_code == 302, response.text
    location = response.headers["location"]
    assert location.startswith("http://localhost/connect?request=dhq_"), location
    return query(location)["request"]


async def code_for(web: httpx.AsyncClient, request: str, device: str) -> str:
    allowed = await web.post(f"/api/v1/connect/{request}/allow", json={"device_name": device})
    assert allowed.status_code == 200, allowed.text
    answer = allowed.json()["redirect_to"]
    assert answer.startswith(REDIRECT) and query(answer)["state"] == "st4te"
    return query(answer)["code"]


async def exchange(http: httpx.AsyncClient, client: str, code: str, pkce: Pkce, **changes: Any) -> httpx.Response:
    form = {
        "grant_type": "authorization_code",
        "client_id": client,
        "code": code,
        "code_verifier": pkce.verifier,
        "redirect_uri": REDIRECT,
    } | changes
    return await http.post("/token", data=form)


async def refresh(http: httpx.AsyncClient, client: str, token: str) -> httpx.Response:
    return await http.post("/token", data={"grant_type": "refresh_token", "client_id": client, "refresh_token": token})


async def connect(hub: "Hub", web: httpx.AsyncClient, device: str, **registration: Any) -> tuple[str, dict[str, Any]]:
    """The whole flow: (client id, token answer)."""
    http, pkce = hub.client(), Pkce()
    client = await client_id(http, **registration)
    code = await code_for(web, await request_id(http, client, pkce), device)
    answer = await exchange(http, client, code, pkce)
    assert answer.status_code == 200, answer.text
    return client, answer.json()


async def device_token(hub: "Hub", web: httpx.AsyncClient, device: str) -> str:
    _, tokens = await connect(hub, web, device)
    return str(tokens["access_token"])
