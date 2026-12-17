"""E2E clients (standard library only): the owner's web session, an MCP client over HTTP, the devhub CLI.

Each client talks to a running dev-hub exactly as a browser, an agent or a machine would: no import of server
code, so the e2e run checks the deployed contract.
"""

from __future__ import annotations

import http.cookiejar
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "clients" / "claude-code-plugin"


class StepFailed(AssertionError):
    pass


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise StepFailed(message)


class OwnerSession:
    """The owner in the web UI: cookie session plus the CSRF header on changes."""

    def __init__(self, base: str) -> None:
        self.base = base
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method)
        request.add_header("Content-Type", "application/json")
        request.add_header("X-DevHub-Request", "1")
        try:
            with self.opener.open(request, timeout=60) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            return exc.code, json.loads(raw) if raw else None

    def ok(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        status, data = self.call(method, path, body)
        expect(status < 300, f"{method} {path} → {status} {data}")
        return data


class McpClient:
    """Streamable HTTP, stateless, JSON responses (tech design D10.7): one JSON-RPC request per POST."""

    def __init__(self, base: str, token: str) -> None:
        self.url = base + "/mcp"
        self.token = token
        self._id = 0
        self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "devhub-e2e", "version": "0"}})

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}).encode()
        request = urllib.request.Request(self.url, data=body, method="POST")
        request.add_header("Authorization", f"Bearer {self.token}")
        request.add_header("Content-Type", "application/json")
        request.add_header("Accept", "application/json, text/event-stream")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                answer = json.loads(response.read())
        except urllib.error.HTTPError as exc:
            raise StepFailed(f"MCP {method} → HTTP {exc.code}: {exc.read()[:300]!r}") from exc
        expect("error" not in answer, f"MCP {method} → {answer.get('error')}")
        return answer["result"]

    def call(self, tool: str, **args: Any) -> dict[str, Any]:
        result = self._rpc("tools/call", {"name": tool, "arguments": args})
        if result.get("isError"):
            return {"error": result["content"][0]["text"]}
        return result.get("structuredContent") or {}

    def tools(self) -> list[str]:
        return [t["name"] for t in self._rpc("tools/list", {})["tools"]]


class Cli:
    """One machine's `devhub` CLI: its own token and its own working folder."""

    def __init__(self, base: str, token: str, folder: Path) -> None:
        self.env = {**os.environ, "DEVHUB_URL": base, "DEVHUB_TOKEN": token, "PYTHONPATH": str(PLUGIN),
                    "PYTHONIOENCODING": "utf-8"}
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def run(self, *args: str, ok: bool = True) -> tuple[int, Any, str]:
        done = subprocess.run([sys.executable, "-m", "devhub_cli", "--json", *args], cwd=self.folder, env=self.env,
                              capture_output=True, text=True, encoding="utf-8", timeout=600)
        try:
            data = json.loads(done.stdout) if done.stdout.strip() else None
        except ValueError:
            data = None
        if ok:
            expect(done.returncode == 0, f"devhub {' '.join(args)} → exit {done.returncode}\n{done.stderr}")
        return done.returncode, data, done.stderr
