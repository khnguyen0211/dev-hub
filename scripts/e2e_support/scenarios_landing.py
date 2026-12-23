"""S25: which page "/" answers (plan 011 D8, D9). The stack of e2e runs with `DEVHUB_LANDING=on`; two throwaway containers of the same proxy
image show the other two cases: the variable missing or empty, and an image without the landing page. Needs the stack that e2e.py starts.
"""

from __future__ import annotations

import http.client
import re
import subprocess
import tempfile
import time
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from e2e_support.clients import ROOT, StepFailed, expect
from e2e_support.scenarios import World

LANDING, APP = "landing", "app"
SESSION = "devhub_session=x"


def ask(base: str, path: str = "/", method: str = "GET", **headers: str) -> tuple[int, str, http.client.HTTPMessage]:
    """Status, which page it is, and the headers. A made-up cookie is enough: the proxy only looks whether it is there."""
    parts = urlsplit(base)
    connection = http.client.HTTPConnection(parts.hostname or "", parts.port, timeout=10)
    try:
        connection.request(method, path, headers={k.replace("_", "-"): v for k, v in headers.items()})
        answer = connection.getresponse()
        body = answer.read().decode("utf-8", "replace")
        page = LANDING if "Shared project memory for your team and its agents</h1>" in body else APP if '<div id="root">' in body else "neither"
        return answer.status, page, answer.headers
    finally:
        connection.close()


def page_text(base: str, cookie: str) -> str:
    request = urllib.request.Request(base + "/", headers={"Cookie": cookie})
    with urllib.request.urlopen(request, timeout=10) as answer:
        return str(answer.read().decode("utf-8"))


@contextmanager
def proxy(*options: str) -> Iterator[str]:
    """A container of the proxy image alone, with the repository's Caddyfile."""
    image = re.search(r"image: (devhub-proxy:\S+)", (ROOT / "compose.yaml").read_text(encoding="utf-8"))
    if image is None:
        raise StepFailed("compose.yaml names no devhub-proxy image")
    started = subprocess.run(["docker", "run", "-d", "--rm", "-p", "127.0.0.1::80", "-v", f"{ROOT / 'deploy' / 'Caddyfile'}:/etc/caddy/Caddyfile:ro",
                              *options, image.group(1)], check=True, capture_output=True, text=True).stdout.strip()
    try:
        port = subprocess.run(["docker", "port", started, "80/tcp"], check=True, capture_output=True, text=True).stdout.split(":")[-1].strip()
        base = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                ask(base)
                break
            except OSError:
                time.sleep(0.2)
        yield base
    finally:
        subprocess.run(["docker", "stop", "-t", "1", started], check=False, capture_output=True)


def s25_landing_page(w: World) -> None:
    for path, cookie, page in [
        ("/", "", LANDING), ("/?utm=1", "", LANDING), ("/", "my_devhub_session=x", LANDING), ("/", SESSION, APP), ("/", f"a=1; {SESSION}", APP),
        ("/", f"{SESSION}; a=1", APP), ("/login", "", APP), ("/join/dhi_sample", "", APP), ("/connect", "", APP), ("/p/sample-project/overview", "", APP),
        ("/landing.html", "", APP), ("/landing.html", SESSION, APP),
    ]:
        status, got, _ = ask(w.base, path, Cookie=cookie) if cookie else ask(w.base, path)
        expect((status, got) == (200, page), f"{path} with cookie {cookie!r}: expected {page}, got {status} {got}")
    _, _, headers = ask(w.base)
    expect(headers["Cache-Control"] == "no-cache" and "Cookie" in (headers.get_all("Vary") or []), f"no cache keeps one answer for the other: {headers}")
    expect("default-src 'self'" in headers["Content-Security-Policy"], "the CSP holds on the landing page")
    status, got, _ = ask(w.base, If_None_Match=headers["Etag"], Cookie=SESSION)
    expect((status, got) == (200, APP), f"the landing page's ETag does not hide the app after sign-in: {status} {got}")
    expect(ask(w.base, method="HEAD")[0] == 200, "HEAD /")
    status, _, api = ask(w.base, "/api/v1/meta")
    expect(status == 200 and api["Content-Type"].startswith("application/json"), "the API answers as before")
    built = re.search(r'src="(/assets/[^"]+\.js)"', page_text(w.base, SESSION))
    for path, wanted, kept in ((built.group(1) if built else "none", 200, "immutable"), ("/assets/gone-abc123.js", 404, "no-store")):
        status, got, answer = ask(w.base, path)
        expect((status, got) == (wanted, "neither") and kept in answer["Cache-Control"], f"{path}: {status} {got} {answer['Cache-Control']}")
    robots = http.client.HTTPConnection(urlsplit(w.base).netloc, timeout=10)
    robots.request("GET", "/robots.txt")
    expect("Disallow: /" in robots.getresponse().read().decode(), "robots.txt keeps the app out of search engines")
    robots.close()

    for options in ((), ("-e", "DEVHUB_LANDING="), ("-e", "DEVHUB_LANDING=off")):
        with proxy(*options) as base:
            for path in ("/", "/landing.html"):
                expect(ask(base, path)[:2] == (200, APP), f"{path} is the app with {options or 'no variable'}")
    with tempfile.TemporaryDirectory(prefix="devhub-e2e-srv-") as folder:  # an older image, after a rollback
        Path(folder).chmod(0o755)  # on Linux it is the maker's only, and the container runs as another user
        (Path(folder) / "index.html").write_text('<div id="root"></div>', encoding="utf-8")
        with proxy("-e", "DEVHUB_LANDING=on", "-v", f"{folder}:/srv:ro") as base:
            expect(ask(base)[:2] == (200, APP), "an image without the landing page answers the app")
