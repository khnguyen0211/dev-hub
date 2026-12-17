"""Security baselines: every route needs auth except the public list; tokens never reach a log line."""

import logging

import pytest
from fastapi.routing import APIRoute

from app.api.deps import current_actor
from tests.integration.conftest import Hub

PUBLIC = {
    "/api/health",
    "/api/ready",
    "/api/v1/meta",
    "/api/v1/auth/login",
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
    unprotected = {r.path for r in app.routes if isinstance(r, APIRoute) and not _depends_on_actor(r)}
    assert unprotected <= PUBLIC, f"routes without authentication: {sorted(unprotected - PUBLIC)}"


async def test_tokens_are_redacted_from_logs(hub: Hub, caplog: pytest.LogCaptureFixture) -> None:
    from app.infra.logging import JsonFormatter

    owner = await hub.owner()
    machine, token, _ = await hub.machine(owner, "test-pc")
    caplog.set_level(logging.INFO)
    logging.getLogger("devhub.test").info("calling with %s and Bearer %s", token, token)
    await machine.get("/api/v1/me")
    formatted = "\n".join(JsonFormatter().format(r) for r in caplog.records)
    assert token not in formatted and "dh_[redacted]" in formatted


async def test_answers_carry_security_headers(hub: Hub) -> None:
    response = await hub.client().get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]
