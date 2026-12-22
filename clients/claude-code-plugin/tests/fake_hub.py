"""A stand-in dev-hub for the CLI tests: the OAuth endpoints and /me, on 127.0.0.1, with rotating tokens."""

import base64
import hashlib
import json
import os
import re
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlsplit


class FakeHub:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.clients: dict[str, dict[str, Any]] = {}
        self.challenge = ""
        self.serial = 0
        self.access, self.refresh = "", ""
        self.refuse_refresh = False
        hub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                pass

            def do_GET(self) -> None:  # noqa: N802
                hub.calls.append((f"GET {self.path}", {}))
                if self.path == "/.well-known/oauth-authorization-server":
                    return self.answer(200, {"issuer": hub.url + "/"})
                if self.headers["Authorization"] != f"Bearer {hub.access}":
                    return self.answer(401, {"error": {"code": "unauthenticated", "message": "Sign in.", "details": {}}})
                self.answer(200, {"name": "An Tran", "email": "an@example.com", "device": {"name": "dev-pc"}})

            def do_POST(self) -> None:  # noqa: N802
                raw = self.rfile.read(int(self.headers["Content-Length"])).decode()
                match self.headers["Content-Type"]:
                    case "application/json":
                        body = json.loads(raw)
                    case "application/x-www-form-urlencoded":
                        body = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
                    case _:
                        body = {"raw": raw}
                hub.calls.append((f"POST {self.path}", body))
                self.answer(*hub.post(self.path, body, self.headers["Authorization"]))

            def answer(self, status: int, data: dict[str, Any]) -> None:
                content = json.dumps(data).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def tokens(self) -> dict[str, Any]:
        self.serial += 1
        self.access, self.refresh = f"dha_access{self.serial}", f"dhr_refresh{self.serial}"
        return {"access_token": self.access, "refresh_token": self.refresh, "expires_in": 3600}

    def post(self, path: str, body: dict[str, Any], authorization: str | None) -> tuple[int, dict[str, Any]]:
        if path == "/register":
            client_id = f"client-{len(self.clients) + 1}"
            self.clients[client_id] = body
            return 201, {"client_id": client_id}
        if path == "/token" and body["client_id"] not in self.clients:
            return 401, {"error": "invalid_client"}
        if path == "/token" and body["grant_type"] == "refresh_token":
            if self.refuse_refresh or body["refresh_token"] != self.refresh:
                return 400, {"error": "invalid_grant"}
            return 200, self.tokens()
        if path == "/token":
            digest = base64.urlsafe_b64encode(hashlib.sha256(body["code_verifier"].encode()).digest())
            return (200, self.tokens()) if digest.decode().rstrip("=") == self.challenge else (400, {})
        if path == "/revoke":
            return 200, {}
        return (200, {"ok": True}) if authorization == f"Bearer {self.access}" else (401, {"error": {}})

    def sent(self, request: str) -> list[dict[str, Any]]:
        return [body for name, body in self.calls if name == request]

    def browser(self, answer: dict[str, str]) -> Any:
        """Stands in for `webbrowser.open`: remembers the challenge and calls the CLI back, as the web page does."""
        def open_address(address: str) -> bool:
            query = {k: v[0] for k, v in parse_qs(urlsplit(address).query).items()}
            self.challenge = query["code_challenge"]
            self.asked = query
            threading.Thread(target=call_back, args=(query["redirect_uri"], answer | {"state": query["state"]})).start()
            return True
        return open_address


class ScriptedHub:
    """Answers each request with the next step of `script`: `(status, body[, retry_after])`, `"lost"` (the request is taken,
    the connection closes without an answer), `"half"` (closes inside the answer) or `"early 413"` (refuses an upload
    before its end). `keys` holds the `client_key` of every upload that arrived."""

    def __init__(self) -> None:
        self.script: list[Any] = []
        self.keys: list[str] = []
        self.paths: list[str] = []
        self.bodies: list[bytes] = []
        hub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                pass

            def do_GET(self) -> None:  # noqa: N802
                self.take()

            def do_POST(self) -> None:  # noqa: N802
                self.take()

            def take(self) -> None:
                hub.paths.append(f"{self.command} {self.path}")
                step = hub.script.pop(0)
                self.close_connection = True
                if step == "early 413":
                    return self.answer(413, {"error": {"code": "too_large", "message": "The file is too large."}})
                body = self.rfile.read(int(self.headers["Content-Length"] or 0))
                hub.bodies.append(body)
                if found := re.search(rb'"client_key": "([^"]+)"', body):
                    hub.keys.append(found.group(1).decode())
                if step == "lost":
                    return None
                if step == "half":
                    self.send_response(200)
                    self.send_header("Content-Length", "500")
                    self.end_headers()
                    self.wfile.write(b'{"number"')
                    return None
                return self.answer(*step)

            def answer(self, status: int, data: Any, retry_after: str | None = None) -> None:
                content = json.dumps(data).encode()
                self.send_response(status)
                if retry_after:
                    self.send_header("Retry-After", retry_after)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def call_back(redirect_uri: str, query: dict[str, str]) -> None:
    import urllib.error
    import urllib.parse
    import urllib.request

    def get(values: dict[str, str]) -> None:
        try:
            urllib.request.urlopen(f"{redirect_uri}?{urllib.parse.urlencode(values)}", timeout=10).read()
        except urllib.error.HTTPError:
            pass

    get(query | {"state": "forged"})  # a page that guesses must not end the wait
    get(query)


def private_home(test: Any) -> str:
    """Points the credentials folder at a temporary one for the test."""
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    patch = mock.patch.dict(os.environ, {"APPDATA": folder.name, "XDG_CONFIG_HOME": folder.name})
    patch.start()
    test.addCleanup(patch.stop)
    return folder.name
