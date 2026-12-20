"""A stand-in for Resend's API for the e2e stack (plan 008). It runs INSIDE the server container, on 127.0.0.1, so the
server keeps its rule "plain HTTP only on a loopback host"; nothing leaves the machine and no real key is used.

  python resend_stub.py PORT

  POST /emails   records the call and answers {"id": ...}, or the error status set below
  GET  /_sent    the recorded calls: [{"headers": {...}, "body": {...}}]
  POST /_status  {"status": 500} makes every later /emails answer that status (200 = normal again)

Standard library only: the server image has nothing else.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

SENT: list[dict[str, Any]] = []
STATE = {"status": 200}
KEPT_HEADERS = ("authorization", "user-agent", "content-type")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: Any) -> None:
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        self._send(200 if self.path == "/_sent" else 404, SENT if self.path == "/_sent" else {})

    def do_POST(self) -> None:  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        if self.path == "/_status":
            STATE["status"] = int(body["status"])
            self._send(200, STATE)
        elif self.path == "/emails" and STATE["status"] >= 300:
            self._send(STATE["status"], {"statusCode": STATE["status"], "name": "application_error", "message": "e2e"})
        elif self.path == "/emails":
            headers = {k: self.headers.get(k, "") for k in KEPT_HEADERS}
            SENT.append({"headers": headers, "body": body})
            self._send(200, {"id": f"e2e-{len(SENT)}"})
        else:
            self._send(404, {})

    def log_message(self, *args: object) -> None:
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
