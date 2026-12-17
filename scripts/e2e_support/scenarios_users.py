"""Plan 003 scenarios on top of the plan 001 data: S13 invite and accept, S14 join from a link, S15 revoke a device.

Requirements S2, S3, S6, S7, S8 and S9 (users, roles, invitations, devices), through the REST API exactly as the web
app calls it, plus the refusals an agent's device token must meet (web-session-only actions, FR-10).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from e2e_support.clients import WebSession, expect, mcp_post
from e2e_support.scenarios import AN, BINH, DEV, P, TEST, World, join_token

LAB = "/api/v1/projects/bench-lab"


def s13_invite_and_accept(w: World) -> None:
    """Binh creates a project and invites An, who already is a user: decline first, then accept."""
    created = w.binh.ok("POST", "/api/v1/projects", {"name": "bench-lab", "description": "Bench rigs"})
    expect(created["role"] == "owner" and "manage_users" in created["permissions"], f"creator {created}")
    w.an.refused("GET", LAB, status=404, reason=None)  # no role yet: the project does not exist for An
    w.binh.refused("POST", f"{LAB}/invitations", {"email": w.admin_email, "role": "member"}, status=403,
                   token=w.mcp_tokens[TEST])  # a device token cannot invite (FR-10)
    first = w.binh.ok("POST", f"{LAB}/invitations", {"email": w.admin_email, "role": "member"})
    w.binh.refused("POST", f"{LAB}/invitations", {"email": w.admin_email.upper(), "role": "owner"}, status=409,
                   reason="invitation_pending")
    mine = w.an.ok("GET", "/api/v1/me/invitations")
    expect([(i["project"], i["role"], i["invited_by"]) for i in mine] == [("bench-lab", "member", BINH)], f"{mine}")
    w.an.ok("POST", f"/api/v1/me/invitations/{first['invitation']['id']}/decline")
    expect(w.an.ok("GET", "/api/v1/me/invitations") == [], "declined invitation left An's list")
    expect(w.binh.ok("GET", f"{LAB}/invitations") == [], "declined invitation left Binh's pending list")
    second = w.binh.ok("POST", f"{LAB}/invitations", {"email": w.admin_email, "role": "member"})
    w.an.refused("POST", f"/api/v1/me/invitations/{second['invitation']['id']}/accept", status=403,
                 token=w.mcp_tokens[DEV])  # accepting needs the web session too
    project = w.an.ok("POST", f"/api/v1/me/invitations/{second['invitation']['id']}/accept")
    expect(project["name"] == "bench-lab" and project["role"] == "member", f"accepted {project}")
    w.binh.refused("POST", f"{LAB}/invitations", {"email": w.admin_email, "role": "member"}, status=409,
                   reason="already_in_project")
    listed = w.dev.run("whoami")[1]
    expect(listed["device"] == DEV, "An's device still signed in")
    mcp_projects = w.mcp(DEV).call("list_projects")
    expect({p["name"] for p in mcp_projects["result"]} == {"sample-project", "bench-lab"}, f"{mcp_projects}")


def s14_join_from_a_link(w: World) -> None:
    """An invites Chi, withdraws, invites again, takes a new link; Chi joins with the newest link only."""
    chi = WebSession(w.base)
    chi_email, chi_password = "chi@example.com", "e2e-" + uuid.uuid4().hex
    expect(chi.ok("GET", "/api/v1/auth/session") == {"user": None}, "signed out: /auth/session answers 200, no user (I27)")
    chi.refused("GET", "/api/v1/me", status=401)  # devices keep the 401
    withdrawn = w.an.ok("POST", f"{P}/invitations", {"email": chi_email, "role": "member"})
    w.an.ok("DELETE", f"{P}/invitations/{withdrawn['invitation']['id']}")
    closed = chi.ok("GET", f"/api/v1/join/{join_token(withdrawn['link'], w.base)}")
    expect(closed["state"] == "closed", f"a withdrawn link is no longer valid {closed}")
    invited = w.an.ok("POST", f"{P}/invitations", {"email": chi_email, "role": "member"})
    renewed = w.an.ok("POST", f"{P}/invitations/{invited['invitation']['id']}/link")
    old, new = join_token(invited["link"], w.base), join_token(renewed["link"], w.base)
    expect(old != new, "a new link differs")
    chi.refused("GET", f"/api/v1/join/{old}", status=404)  # only the newest link's hash is kept (D10.6)
    chi.refused("POST", f"/api/v1/join/{new}", {"display_name": "Chi Pham", "password": "short"}, status=422)
    me = chi.ok("POST", f"/api/v1/join/{new}", {"display_name": "Chi Pham", "password": chi_password})
    expect(me["name"] == "Chi Pham" and me["email"] == chi_email, f"joined {me}")
    expect(chi.ok("GET", "/api/v1/auth/session")["user"]["name"] == "Chi Pham", "joined: /auth/session names Chi")
    expect([p["name"] for p in chi.ok("GET", "/api/v1/projects")] == ["sample-project"], "Chi sees one project")
    chi.refused("POST", f"/api/v1/join/{new}", {"display_name": "Chi Pham", "password": chi_password},
                status=409, reason="invitation_closed")
    roles = {u["name"]: u["role"] for u in w.an.ok("GET", f"{P}/users")}
    expect(roles == {AN: "owner", BINH: "member", "Chi Pham": "member"}, f"users {roles}")
    w.an.refused("POST", f"{P}/leave", status=409, reason="last_owner")
    chi_id = next(u["user_id"] for u in w.an.ok("GET", f"{P}/users") if u["name"] == "Chi Pham")
    w.an.ok("PUT", f"{P}/users/{chi_id}", {"role": "owner"})
    chi.ok("POST", f"{P}/leave")  # a second owner may leave
    chi.refused("GET", P, status=404)


def s15_revoke_a_device(w: World) -> None:
    """Binh revokes test-rig-1: its CLI and MCP tokens stop at once; what it pushed stays, credited to it."""
    devices = w.binh.ok("GET", "/api/v1/me/devices")
    rig = next(d for d in devices if d["name"] == TEST)
    expect(len(rig["clients"]) == 2 and rig["last_used_at"], f"one device, two clients {rig}")
    w.binh.refused("POST", f"/api/v1/me/devices/{rig['id']}/revoke", status=403, token=w.mcp_tokens[TEST])
    w.binh.ok("POST", f"/api/v1/me/devices/{rig['id']}/revoke")
    code, _, err = w.test.run("whoami", ok=False)
    expect(code == 1 and "revoked" in err and "dhr_" not in err, f"revoked CLI: {code} {err}")
    status, _ = mcp_post(w.base + "/mcp", w.mcp_tokens[TEST], {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    expect(status == 401, f"revoked MCP token → {status}")
    expect(all(d["name"] != TEST for d in w.binh.ok("GET", "/api/v1/me/devices")), "revoked device left the list")
    entries: list[dict[str, Any]] = w.an.ok("GET", f"{P}/activity?who=test-rig")["entries"]
    expect(any(e["actor"] == f"{BINH} @ {TEST}" and e["via_device"] for e in entries), f"history kept {entries[:3]}")
    expect(w.dev.run("whoami")[1]["device"] == DEV, "An's device is untouched")


SCENARIOS: list[tuple[str, Callable[[World], Any]]] = [
    ("S13 invite and accept", s13_invite_and_accept), ("S14 join from a link", s14_join_from_a_link),
    ("S15 revoke a device", s15_revoke_a_device),
]
