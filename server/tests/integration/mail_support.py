"""An in-process stand-in for the Resend API (the way moto serves S3): a thread on 127.0.0.1 that records every call
and answers by `mode`. Never talks to the real service."""

import json
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

KEY = "re_TestKeyNotReal_0123456789abcdef"  # shaped like a key, not one


@dataclass
class Call:
    path: str
    headers: dict[str, str]
    body: dict[str, Any]


@dataclass
class ResendStub:
    calls: list[Call] = field(default_factory=list)
    status: int = 200  # the answer's HTTP status
    name: str = "validation_error"  # `name` of an error answer
    raw: bytes | None = None  # answer this body as it is (an HTML page, not JSON)
    location: str | None = None  # answer a redirect to this address
    delay: float = 0.0  # seconds before answering
    server: ThreadingHTTPServer | None = None

    def start(self) -> "ResendStub":
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length) or b"{}")
                stub.calls.append(Call(self.path, {k.lower(): v for k, v in self.headers.items()}, body))
                if stub.delay:
                    time.sleep(stub.delay)
                if stub.location:
                    self.send_response(302)
                    self.send_header("Location", stub.location)
                    self.end_headers()
                    return
                if stub.raw is not None:
                    data = stub.raw
                elif stub.status < 300:
                    data = json.dumps({"id": f"stub-{len(stub.calls)}"}).encode()
                else:
                    data = json.dumps(
                        {"statusCode": stub.status, "name": stub.name, "message": "text we never show"}
                    ).encode()
                self.send_response(stub.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    self.wfile.write(data)
                except OSError:  # the client gave up (a timeout test)
                    pass

            def log_message(self, *args: object) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    @property
    def url(self) -> str:
        assert self.server is not None
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def stop(self) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
