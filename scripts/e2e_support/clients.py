"""E2E clients (standard library only): a user's web session, an MCP client over HTTP, the devhub CLI of one device.

Each client talks to a running dev-hub exactly as a browser, an agent or the CLI on a user's device would: no import
of server code, so the e2e run checks the deployed contract. No token ever goes through an environment variable
(plan 003 AC-5): devices sign in through `oauth_client.py`.
"""

from __future__ import annotations

import http.cookiejar
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "clients" / "claude-code-plugin"
DROPPED_ENV = ("DEVHUB_URL", "DEVHUB_TOKEN")  # plan 001's way to sign in: must not be needed, so never passed
# The CLI must print UTF-8 by itself, as an agent on Windows reads it through a pipe (plugin 0.3.2): never forced here.
IO_ENV = ("PYTHONIOENCODING", "PYTHONUTF8")


class StepFailed(AssertionError):
    pass


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise StepFailed(message)


def has_fix(text: str, what: str) -> None:
    """An MCP refusal (ADR 0014): its first line is `code: cause`, then a `Fix:` line (server `mcp/errors.py`)."""
    expect(": " in text.splitlines()[0] and "\nFix: " in text, f"{what}: no cause and fix in {text!r}")


def cli_has_fix(data: Any, what: str) -> None:
    """A CLI refusal with --json: the cause and the fix travel in the document on stdout."""
    expect(isinstance(data, dict) and bool(data.get("cause")) and bool(data.get("fix")), f"{what}: no cause and fix in {data}")


class WebSession:
    """A user in the web UI: cookie session plus the CSRF header on changes."""

    def __init__(self, base: str) -> None:
        self.base = base
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method: str, path: str, body: dict[str, Any] | None = None,
             token: str | None = None) -> tuple[int, Any]:
        """`token` sends a device's access token instead of the cookie (to prove web-only refusals)."""
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method)
        request.add_header("Content-Type", "application/json")
        request.add_header("X-DevHub-Request", "1")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        opener = urllib.request.build_opener() if token else self.opener
        try:
            with opener.open(request, timeout=60) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            return exc.code, json.loads(raw) if raw else None

    def ok(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        status, data = self.call(method, path, body)
        expect(status < 300, f"{method} {path} → {status} {data}")
        return data

    def refused(self, method: str, path: str, body: dict[str, Any] | None = None, *, status: int,
                reason: str | None = None, token: str | None = None) -> dict[str, Any]:
        """The call must answer `status` (and `details.reason`); returns the error object."""
        got, data = self.call(method, path, body, token)
        error = (data or {}).get("error", {}) if isinstance(data, dict) else {}
        expect(got == status, f"{method} {path} → {got} {data}, expected {status}")
        if reason:
            expect(error.get("details", {}).get("reason") == reason, f"{method} {path} reason {error}")
        return error

    def sign_in(self, email: str, password: str) -> dict[str, Any]:
        return dict(self.ok("POST", "/api/v1/auth/login", {"email": email, "password": password}))


class McpClient:
    """Streamable HTTP, stateless, JSON responses: one JSON-RPC request per POST, with a device's access token."""

    def __init__(self, base: str, token: str) -> None:
        self.url = base + "/mcp"
        self.token = token
        self._id = 0
        self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "devhub-e2e", "version": "0"}})

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._id += 1
        status, answer = mcp_post(self.url, self.token, {"jsonrpc": "2.0", "id": self._id, "method": method,
                                                         "params": params})
        expect(status == 200, f"MCP {method} → HTTP {status}: {str(answer)[:300]}")
        expect("error" not in answer, f"MCP {method} → {answer.get('error')}")
        return dict(answer["result"])

    def call(self, tool: str, **args: Any) -> dict[str, Any]:
        result = self._rpc("tools/call", {"name": tool, "arguments": args})
        if result.get("isError"):
            return {"error": result["content"][0]["text"]}
        return result.get("structuredContent") or {}

    def tools(self) -> list[str]:
        return [t["name"] for t in self._rpc("tools/list", {})["tools"]]


def mcp_post(url: str, token: str, message: dict[str, Any]) -> tuple[int, Any]:
    """(HTTP status, JSON answer or the raw text) of one MCP message; a refusal is a status, not an exception."""
    request = urllib.request.Request(url, data=json.dumps(message).encode(), method="POST")
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


class Cli:
    """The `devhub` CLI on one user's device: its own working folder and its own configuration folder, where
    `devhub login` keeps the credentials file (APPDATA on Windows, XDG_CONFIG_HOME elsewhere). `plugin` is the folder of
    the plugin to run: the one of this repository, or an older one (scripts/upgrade_rehearsal.py)."""

    def __init__(self, base: str, folder: Path, config: Path, plugin: Path = PLUGIN) -> None:
        self.base = base
        self.folder, self.config = folder, config
        env = {k: v for k, v in os.environ.items() if k not in DROPPED_ENV + IO_ENV}
        self.env = {**env, "APPDATA": str(config), "XDG_CONFIG_HOME": str(config), "PYTHONPATH": str(plugin)}
        leaked = [k for k, v in self.env.items() if re.search(r"\bdh[akr]_", v)]
        expect(not leaked, f"a token is in the environment of the CLI: {leaked}")  # AC-5: the sign-in is the only way
        folder.mkdir(parents=True, exist_ok=True)
        config.mkdir(parents=True, exist_ok=True)

    def command(self, *args: str) -> list[str]:
        return [sys.executable, "-m", "devhub_cli", "--json", *args]

    def run(self, *args: str, ok: bool = True) -> tuple[int, Any, str]:
        done = subprocess.run(self.command(*args), cwd=self.folder, env=self.env, capture_output=True, text=True,
                              encoding="utf-8", timeout=600)
        try:
            data = json.loads(done.stdout) if done.stdout.strip() else None
        except ValueError:
            data = None
        if ok:
            expect(done.returncode == 0, f"devhub {' '.join(args)} → exit {done.returncode}\n{done.stderr}")
        return done.returncode, data, done.stderr
