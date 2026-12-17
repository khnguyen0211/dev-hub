"""Security baselines: every route needs auth except the public list; tokens never reach a log line."""

import logging
import re

import pytest
from fastapi.routing import APIRoute

from app.api.deps import current_actor
from app.infra.logging import JsonFormatter
from tests.integration.conftest import Hub
from tests.integration.helpers import api_routes
from tests.integration.support_auth import Pkce, client_id, code_for, exchange, refresh, request_id

PUBLIC = {
    "/api/health",
    "/api/ready",
    "/api/v1/meta",
    "/api/v1/auth/login",
    "/api/v1/auth/session",  # who is signed in: a 200 with no user when signed out (I27)
    "/api/v1/join/{token}",
    "/api/v1/join/{token}/decline",
    "/api/{rest:path}",  # the JSON 404 of unknown API paths
    "/api/openapi.json",
    "/api/docs",
    "/api/docs/oauth2-redirect",
}


def _depends_on_actor(route: APIRoute) -> bool:
    stack = list(route.dependant.dependencies)
    while stack:
        dep = stack.pop()
        if dep.call is current_actor:
            return True
        stack.extend(dep.dependencies)
    return False


def test_every_route_requires_an_actor_except_public(app) -> None:  # type: ignore[no-untyped-def]
    unprotected = {r.path for r in api_routes(app) if not _depends_on_actor(r)}
    assert unprotected <= PUBLIC, f"routes without authentication: {sorted(unprotected - PUBLIC)}"


async def test_no_secret_reaches_a_log_line(hub: Hub, caplog: pytest.LogCaptureFixture) -> None:
    """Every secret in the app's own log, over the whole life of a user and a device (D2.2 logging)."""
    caplog.set_level(logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # the test's own client, not the app
    an = await hub.admin()
    await an.post("/api/v1/projects", json={"name": "sample-project"})
    http, pkce = hub.client(), Pkce()
    client = await client_id(http)
    request = await request_id(http, client, pkce)
    code = await code_for(an, request, "dev-pc")
    tokens = (await exchange(http, client, code, pkce)).json()
    await refresh(http, client, tokens["refresh_token"])
    invited = await an.post("/api/v1/projects/sample-project/invitations", json={"email": "b@b.co", "role": "member"})
    link = invited.json()["link"].rsplit("/", 1)[-1]
    await http.get(f"/api/v1/join/{link}")
    await http.get("/api/v1/join/a-malformed-secret")
    for value in (tokens["access_token"], "dh_0a1b2c3d_" + "x" * 32):
        logging.getLogger("devhub.test").info("calling with %s", value)
    text = "\n".join(JsonFormatter().format(r) for r in caplog.records)
    secrets = (request, code, tokens["access_token"], tokens["refresh_token"], link, "a-malformed-secret")
    assert not [s for s in secrets if s in text]
    assert not re.search(r"dh[akrqi]?_[A-Za-z0-9]", text)
    for kept in ("/api/v1/join/[redacted]", "/api/v1/connect/[redacted]/allow", "dha_[redacted]", "dh_[redacted]"):
        assert kept in text, kept


async def test_answers_carry_security_headers(hub: Hub) -> None:
    response = await hub.client().get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]
