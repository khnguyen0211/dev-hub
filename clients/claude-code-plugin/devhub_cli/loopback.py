"""The address the browser returns to after the user allowed or denied: one `/callback` on 127.0.0.1 (RFC 8252)."""

from __future__ import annotations

import hmac
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit

from devhub_cli.config import CliError

WAIT_SECONDS = 300
PAGE = ("<!doctype html><meta charset=utf-8><title>dev-hub</title>"
        "<p style='font:16px system-ui;margin:3rem'>{}</p>")


class _Server(HTTPServer):
    # On Windows SO_REUSEADDR lets two programs share a port: a busy port must be an error there.
    allow_reuse_address = os.name != "nt"


class CallbackListener:
    """Listens from the moment it is built, so the port is ours before the browser opens."""

    def __init__(self, preferred_port: int | None = None) -> None:
        self._answer: dict[str, str] | None = None
        self._state = ""
        self._server = self._bind(preferred_port)
        self.port: int = self._server.server_port
        self.redirect_uri = f"http://127.0.0.1:{self.port}/callback"

    def _bind(self, preferred: int | None) -> _Server:
        listener = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 10  # a connection that sends nothing must not hold the wait

            def log_message(self, *args: Any) -> None:  # the request line holds the code
                pass

            def do_GET(self) -> None:  # noqa: N802 (http.server naming)
                status, text = listener._receive(self.path)
                body = PAGE.format(text).encode()
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(body)

        for port in ([preferred] if preferred else []) + [0]:
            try:
                return _Server(("127.0.0.1", port), Handler)
            except OSError:
                continue  # busy: any free port
        raise CliError("Cannot listen on 127.0.0.1 for the browser's answer.")

    def _receive(self, target: str) -> tuple[int, str]:
        parts = urlsplit(target)
        if parts.path != "/callback":
            return 404, "Nothing here."
        query = {k: v[0] for k, v in parse_qs(parts.query).items()}
        if not hmac.compare_digest(query.get("state", "").encode(), self._state.encode()):
            return 400, "This answer does not belong to the sign-in that is waiting."  # keep waiting for ours
        self._answer = query
        return 200, "Denied. You can close this tab." if "error" in query else "You can close this tab."

    def wait(self, state: str, seconds: float = WAIT_SECONDS) -> dict[str, str]:
        """The query of the one callback that carries our `state`."""
        self._state = state
        deadline = time.monotonic() + seconds
        while self._answer is None:
            left = deadline - time.monotonic()
            if left <= 0:
                raise CliError("Nobody answered in the browser within 5 minutes. Run `devhub login` again.")
            self._server.timeout = min(left, 1.0)
            self._server.handle_request()
        return self._answer

    def close(self) -> None:
        self._server.server_close()
