"""Drives the Resend stand-in (resend_stub.py) that runs inside the e2e server container (plan 008).

The stand-in is copied into the container's writable volume and started there, so the server reaches it on its own
loopback. The e2e script talks to it by running a one-line `python -c` in the same container.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any

PORT = 8025
KEY = "re_e2e_not_a_real_key_0000000000"  # shaped like a key, not one
FROM = "dev-hub <invite@example.com>"
URL = f"http://127.0.0.1:{PORT}"
SCRIPT = Path(__file__).with_name("resend_stub.py")
# argv: path, method, body. Runs in the container, which has only the standard library.
CALL = ("import sys,urllib.request as u;"
        "r=u.Request('http://127.0.0.1:%d'+sys.argv[1],data=sys.argv[3].encode() if sys.argv[3] else None,"
        "method=sys.argv[2],headers={'Content-Type':'application/json'});print(u.urlopen(r,timeout=5).read().decode())") % PORT


def mail_env() -> dict[str, str]:
    """The mail settings of the e2e stack: the stand-in, never the real key of `.env` (the process environment wins)."""
    return {"DEVHUB_MAIL_PROVIDER": "resend", "DEVHUB_MAIL_FROM": FROM, "DEVHUB_RESEND_API_KEY": KEY,
            "DEVHUB_RESEND_API_URL": URL}


class MailStub:
    def __init__(self, root: Path, env: dict[str, str]) -> None:
        self.root, self.env = root, env

    def _compose(self, *args: str, data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(["docker", "compose", "-p", "devhub-e2e", *args], cwd=self.root, env=self.env,
                              input=data, capture_output=True, check=True)

    def start(self) -> None:
        self._compose("exec", "-T", "server", "sh", "-c", "mkdir -p /data/tmp && cat > /data/tmp/resend_stub.py",
                      data=SCRIPT.read_bytes())
        self._compose("exec", "-d", "server", "python", "/data/tmp/resend_stub.py", str(PORT))
        deadline = time.monotonic() + 15
        while True:
            try:
                self.sent()
                return
            except subprocess.CalledProcessError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.5)

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        done = self._compose("exec", "-T", "server", "python", "-c", CALL, path, method, json.dumps(body) if body else "")
        return json.loads(done.stdout)

    def sent(self) -> list[dict[str, Any]]:
        """Every mail the server has handed to the stand-in so far."""
        found: list[dict[str, Any]] = self._call("GET", "/_sent")
        return found

    def answer(self, status: int) -> None:
        """Every later mail gets this HTTP status (200 = the provider works)."""
        self._call("POST", "/_status", {"status": status})
