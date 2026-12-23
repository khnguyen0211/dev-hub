"""AC-6, FR-10, ADR 0032: users, invitations, devices, connect, and deleting a project, a build or a run are refused
to a device token."""

import inspect

import pytest
from fastapi.routing import APIRoute

from app.api.deps import web_session_actor
from tests.integration.conftest import Hub
from tests.integration.helpers import P, api_routes, standard_project

ANY = "0e3cdd0b-8a3f-4c0e-9d65-0d7f7a5d9b11"
WEB_ONLY = [
    ("POST", "/api/v1/auth/logout", None),
    ("POST", f"/api/v1/me/invitations/{ANY}/accept", None),
    ("POST", f"/api/v1/me/invitations/{ANY}/decline", None),
    ("POST", f"/api/v1/me/devices/{ANY}/revoke", None),
    ("PUT", f"{P}/users/{ANY}", {"role": "owner"}),
    ("DELETE", f"{P}/users/{ANY}", None),
    ("POST", f"{P}/leave", None),
    ("POST", f"{P}/invitations", {"email": "x@example.com", "role": "owner"}),
    ("POST", f"{P}/invitations/{ANY}/link", None),
    ("DELETE", f"{P}/invitations/{ANY}", None),
    ("DELETE", f"{P}?confirm=sample-project", None),
    ("DELETE", f"{P}/builds/1.0.0", None),
    ("DELETE", f"{P}/runs/1", None),
    ("GET", "/api/v1/connect/dhq_x", None),
    ("POST", "/api/v1/connect/dhq_x/allow", {"device_name": "dev-pc"}),
    ("POST", "/api/v1/connect/dhq_x/deny", None),
]


async def test_an_owners_device_is_refused_every_web_only_action(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    for method, path, body in WEB_ONLY:
        answer = await dev.request(method, path, json=body)
        assert answer.status_code == 403, (method, path, answer.status_code)
        assert answer.json()["error"]["details"]["reason"] == "web_session_required", path
    assert (await dev.get(P)).status_code == 200


def test_the_list_above_is_every_web_only_route(app) -> None:  # type: ignore[no-untyped-def]
    """A new web-only route must be added to `WEB_ONLY`, and a listed one must keep its dependency."""

    def web_only(route: APIRoute) -> bool:
        return any(d.call is web_session_actor for d in route.dependant.dependencies)

    marked = {(m, r.path) for r in api_routes(app) if web_only(r) for m in r.methods or ()}
    assert len(marked) == len(WEB_ONLY), sorted(marked)


@pytest.mark.parametrize(
    ("service", "methods"),
    [
        ("app.modules.projects.project_users.ProjectUsersService", ["set_role", "remove", "leave"]),
        ("app.modules.projects.service.ProjectsService", ["delete_project"]),
        ("app.modules.builds.service.BuildsService", ["delete"]),
        ("app.modules.runs.service.RunsService", ["delete"]),
        ("app.modules.invitations.service.InvitationsService", ["create", "new_link", "withdraw", "accept", "decline"]),
        ("app.modules.devices.service.DevicesService", ["revoke"]),
        ("app.modules.oauth.connect.ConnectService", ["view", "allow", "deny"]),
    ],
)
def test_the_service_checks_it_too(service: str, methods: list[str]) -> None:
    """The route's dependency is the first line; the rule itself lives in the service (one rule, one place)."""
    import importlib

    module, name = service.rsplit(".", 1)
    cls = getattr(importlib.import_module(module), name)
    source = inspect.getsource(cls)
    helpers = [
        n for n, f in inspect.getmembers(cls, inspect.isfunction) if "require_web_session" in inspect.getsource(f)
    ]
    assert "require_web_session" in source
    for method in methods:
        body = inspect.getsource(getattr(cls, method))
        assert any(f"{h}(" in body for h in [*helpers, "require_web_session"]), f"{service}.{method}"
