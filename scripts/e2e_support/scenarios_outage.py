"""S16: the database goes down while devices are signed in (plan 003 D7, I33), on the real stack.

The e2e stops the database container, so the server meets what production would: its database host gone. A client
that renews its access token then must hear "try again" (503 `temporarily_unavailable` with `Retry-After`), never a
400 that would make it drop the grant; REST answers 503 `unavailable`. When the database is back, the same refresh
token works and the device carries on. Runs only when the e2e owns the stack (not with `--url`).
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from collections.abc import Callable

from e2e_support.clients import McpClient, expect, mcp_post
from e2e_support.oauth_client import connect_mcp_client, refresh
from e2e_support.scenarios import World

OUTAGE_DEVICE = "outage-pc"


def _ready(base: str) -> int:
    try:
        with urllib.request.urlopen(base + "/api/ready", timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except OSError:
        return 0


def s16_database_down(w: World, database: Callable[[bool], None]) -> None:
    client, tokens = connect_mcp_client(w.base, w.an, OUTAGE_DEVICE)
    database(False)
    try:
        expect(_ready(w.base) == 503, "the server says it cannot reach its database")
        status, answer, headers = refresh(w.base, client, tokens["refresh_token"])
        expect(status == 503 and answer.get("error") == "temporarily_unavailable",
               f"refresh with the database down → {status} {answer}")
        expect(int(headers.get("Retry-After", "0")) > 0, f"Retry-After on the 503: {headers.get('Retry-After')}")
        mcp, said = mcp_post(w.base + "/mcp", tokens["access_token"], {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        expect(mcp == 503, f"an agent's MCP call with the database down → {mcp} {str(said)[:120]}")  # I35
        rest, error = w.an.call("GET", "/api/v1/me/devices")
        expect(rest == 503 and error["error"]["code"] == "unavailable", f"REST with the database down → {rest} {error}")
    finally:
        database(True)
    deadline = time.monotonic() + 90
    while _ready(w.base) != 200:
        expect(time.monotonic() < deadline, "the server did not reach its database again within 90 s")
        time.sleep(1)
    status, renewed, _ = refresh(w.base, client, tokens["refresh_token"])
    expect(status == 200 and renewed["refresh_token"] != tokens["refresh_token"],
           f"the same refresh token after the outage → {status} {renewed.get('error')}")
    projects = McpClient(w.base, renewed["access_token"]).call("list_projects")
    expect("sample-project" in [p["name"] for p in projects["result"]], f"the device carries on: {projects}")
    device = next(d for d in w.an.ok("GET", "/api/v1/me/devices") if d["name"] == OUTAGE_DEVICE)
    w.an.ok("POST", f"/api/v1/me/devices/{device['id']}/revoke")  # the browser walks see An's two-user world only
