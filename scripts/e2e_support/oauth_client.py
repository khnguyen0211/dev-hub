"""Device sign-in for the e2e run (plan 003 D9.1), as a person at the browser would do it, standard library only.

- `cli_login`: runs `devhub login <url> --no-browser --device X`, reads the `Open:` line, follows `/authorize` to the
  connect request, allows it with the user's web session, then opens `redirect_to`, so the CLI's own listener gets the
  code and finishes the sign-in itself.
- `connect_mcp`: does what Claude Code does on `/mcp` → Authenticate (dynamic registration with a Claude Code-like
  body, PKCE S256, the same connect page, the code exchange) and returns the access token for `McpClient`;
  `connect_mcp_client` keeps the client id and the refresh token, which `refresh` renews (S16).
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import subprocess
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from e2e_support.clients import Cli, StepFailed, WebSession, expect

MCP_REDIRECT = "http://localhost:53682/callback"  # never opened: the code is read from `redirect_to`
MCP_REGISTRATION = {"client_name": "Claude Code (dev-hub)", "redirect_uris": [MCP_REDIRECT],
                    "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
                    "token_endpoint_auth_method": "none"}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None  # the 302 itself is the answer we read


def query_of(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def connect_request(authorize_url: str) -> str:
    """Follows `/authorize` one hop: the server answers 302 to `<public_url>/connect?request=dhq_…`."""
    try:
        urllib.request.build_opener(_NoRedirect).open(authorize_url, timeout=30)
    except urllib.error.HTTPError as exc:
        location = exc.headers.get("Location", "")
        expect(exc.code == 302 and "/connect?request=dhq_" in location, f"/authorize → {exc.code} {location}")
        return query_of(location)["request"]
    raise StepFailed("/authorize did not redirect to the connect page")


def allow(web: WebSession, request: str, device: str, suggested: str | None = None) -> str:
    """The user on the connect page: sees the request, names the device, presses Allow; returns `redirect_to`."""
    view = web.ok("GET", f"/api/v1/connect/{request}")
    if suggested is not None:
        expect(view["suggested_device"] == suggested, f"suggested device {view}")
    return str(web.ok("POST", f"/api/v1/connect/{request}/allow", {"device_name": device})["redirect_to"])


def cli_login(cli: Cli, web: WebSession, device: str) -> dict[str, Any]:
    """`devhub login` on `cli`'s device as the user of `web`; returns its `--json` answer."""
    process = subprocess.Popen(cli.command("login", cli.base, "--no-browser", "--device", device), cwd=cli.folder,
                               env=cli.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                               encoding="utf-8")
    try:
        address = ""
        assert process.stderr is not None
        for line in process.stderr:  # ends when the CLI exits early
            if line.startswith("Open: "):
                address = line.removeprefix("Open: ").strip()
                break
        expect(address.startswith(cli.base + "/authorize?"), f"devhub login printed no Open: line ({address!r})")
        redirect_to = allow(web, connect_request(address), device, suggested=device)
        with urllib.request.urlopen(redirect_to, timeout=30) as response:  # the CLI's loopback listener
            expect(response.status == 200, f"loopback answered {response.status}")
        out, err = process.communicate(timeout=120)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
    expect(process.returncode == 0, f"devhub login → exit {process.returncode}: {err}")
    expect("dha_" not in out + err and "dhr_" not in out + err, "devhub login printed a token")
    return dict(json.loads(out))


def _post(url: str, body: bytes, content_type: str) -> tuple[int, dict[str, Any]]:
    request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": content_type})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"{}")


def connect_mcp(base: str, web: WebSession, device: str) -> str:
    """An MCP client of the user of `web` on `device`: register, authorize, allow, exchange; the access token."""
    return str(connect_mcp_client(base, web, device)[1]["access_token"])


def refresh(base: str, client_id: str, refresh_token: str) -> tuple[int, dict[str, Any], dict[str, str]]:
    """(status, answer, headers) of one refresh at `/token`, the way Claude Code renews its access token."""
    body = urlencode({"grant_type": "refresh_token", "client_id": client_id, "refresh_token": refresh_token})
    request = urllib.request.Request(base + "/token", data=body.encode(), method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read()), dict(response.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            answer = json.loads(raw or b"{}")
        except ValueError:
            answer = {"raw": raw[:200].decode("utf-8", "replace")}
        return exc.code, answer, dict(exc.headers)


def connect_mcp_client(base: str, web: WebSession, device: str) -> tuple[str, dict[str, Any]]:
    """`connect_mcp`, keeping what a client keeps: (client id, the whole token answer with its refresh token)."""
    status, client = _post(base + "/register", json.dumps(MCP_REGISTRATION).encode(), "application/json")
    expect(status == 201 and client.get("token_endpoint_auth_method") == "none" and "client_secret" not in client,
           f"/register → {status} {client}")
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(16)
    authorize = base + "/authorize?" + urlencode({
        "response_type": "code", "client_id": client["client_id"], "redirect_uri": MCP_REDIRECT,
        "code_challenge": challenge, "code_challenge_method": "S256", "state": state, "resource": base + "/mcp"})
    answer = query_of(allow(web, connect_request(authorize), device))
    expect(answer.get("state") == state and "code" in answer, f"redirect_to carries {sorted(answer)}")
    status, tokens = _post(base + "/token", urlencode({
        "grant_type": "authorization_code", "client_id": client["client_id"], "code": answer["code"],
        "code_verifier": verifier, "redirect_uri": MCP_REDIRECT, "resource": base + "/mcp"}).encode(),
        "application/x-www-form-urlencoded")
    expect(status == 200 and str(tokens.get("access_token", "")).startswith("dha_"), f"/token → {status}")
    return str(client["client_id"]), tokens
