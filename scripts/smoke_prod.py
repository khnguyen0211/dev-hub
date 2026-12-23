"""Smoke test of a running dev-hub from outside (plan 004 D5.3): `python scripts/smoke_prod.py https://<domain>`.

Runs on any PC with Python 3: standard library only. Each check prints PASS, FAIL or SKIP; the last line is GREEN or
`RED: n check(s) failed`; the exit code is 0 only when nothing failed (2 when the URL is refused).

- https://<domain>: every check, TLS verified.
- http://localhost:<port> (the local stack): the redirect, the closed ports and HSTS are skipped.
- https://localhost with --insecure (the prod-like stack on the PC, Caddy's internal CA, D12 F3): the closed ports are
  skipped, since a PC has its own services on them. --insecure is refused for any other host.
"""

from __future__ import annotations

import argparse
import json
import socket
import ssl
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlsplit

TIMEOUT_S = 10
PORT_TIMEOUT_S = 3
CLOSED_PORTS = (5432, 8000, 8081)
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
REQUIRED_HEADERS = {
    "Content-Security-Policy": None,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": None,
}


class UrlRefused(ValueError):
    """The base URL is not one this script may check."""


@dataclass
class Target:
    base: str
    host: str
    https: bool
    local: bool
    context: ssl.SSLContext | None = field(default=None, repr=False)


@dataclass
class Answer:
    status: int
    headers: dict[str, str]
    body: bytes

    def header(self, name: str) -> str | None:
        return next((v for k, v in self.headers.items() if k.lower() == name.lower()), None)


def parse_target(url: str, insecure: bool = False) -> Target:
    parts = urlsplit(url.strip())
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or not host:
        raise UrlRefused(f"not an http(s) URL: {url}")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise UrlRefused(f"give the base URL only, without a path: {url}")
    local = host in LOCAL_HOSTS
    if parts.scheme == "http" and not local:
        raise UrlRefused("plain http is allowed only for localhost; production is https")
    if insecure and not (local and parts.scheme == "https"):
        raise UrlRefused("--insecure is allowed only for https://localhost (Caddy's internal CA)")
    context = None
    if parts.scheme == "https":
        context = ssl.create_default_context()
        if insecure:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
    return Target(f"{parts.scheme}://{parts.netloc}", host, parts.scheme == "https", local, context)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        return None


def fetch(url: str, context: ssl.SSLContext | None, method: str = "GET", data: bytes | None = None,
          headers: dict[str, str] | None = None, follow: bool = True) -> Answer:
    """One request; an HTTP error status is an answer, not an exception. Network errors raise OSError."""
    handlers: list[urllib.request.BaseHandler] = [urllib.request.HTTPSHandler(context=context)]
    if not follow:
        handlers.append(_NoRedirect())
    opener = urllib.request.build_opener(*handlers)
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with opener.open(request, timeout=TIMEOUT_S) as response:
            return Answer(response.status, dict(response.headers.items()), response.read())
    except urllib.error.HTTPError as error:
        return Answer(error.code, dict(error.headers.items()), error.read())


# Each check returns None when it passes, else the reason it failed.

def check_home(answer: Answer) -> str | None:
    if answer.status != 200:
        return f"status {answer.status}, expected 200"
    kind = answer.header("Content-Type") or ""
    return None if kind.startswith("text/html") else f"Content-Type {kind!r}, expected text/html"


def check_app(answer: Answer) -> str | None:
    """`/` may be the landing page (DEVHUB_LANDING), so the app is asked for where it always is."""
    if reason := check_home(answer):
        return reason
    return None if b'<div id="root">' in answer.body else "not the page of the web app"


def check_headers(answer: Answer, https: bool) -> str | None:
    problems = []
    for name, expected in REQUIRED_HEADERS.items():
        value = answer.header(name)
        if value is None:
            problems.append(f"{name} missing")
        elif expected is not None and value != expected:
            problems.append(f"{name} is {value!r}, expected {expected!r}")
    if answer.header("Server") is not None:
        problems.append(f"Server header present ({answer.header('Server')!r})")
    if https and answer.header("Strict-Transport-Security") is None:
        problems.append("Strict-Transport-Security missing")
    return "; ".join(problems) or None


def check_status(answer: Answer, expected: int = 200) -> str | None:
    return None if answer.status == expected else f"status {answer.status}, expected {expected}"


def check_meta(answer: Answer, commit: str | None = None) -> str | None:
    """The versions and the MCP path; with `commit`, the server must answer that commit (plan 005 FR-16)."""
    if answer.status != 200:
        return f"status {answer.status}, expected 200"
    try:
        value = json.loads(answer.body)
    except ValueError:
        return "the answer is not JSON"
    if not isinstance(value, dict):
        return "the answer is not a JSON object"
    missing = [key for key in ("server_version", "mcp_path") if not value.get(key)]
    if missing:
        return f"no {' and no '.join(missing)} in the answer"
    answered = value.get("commit") or ""
    # `git rev-parse --short` may give another length on another clone: one must start the other (7 characters min).
    if commit is not None and not (min(len(answered), len(commit)) >= 7 and
                                   (answered.startswith(commit) or commit.startswith(answered))):
        return f"the server answers commit {answered or 'none'}, expected {commit}"
    return None


def meta_label(answer: Answer) -> str:
    """`0.3.0 · c650089` (the version alone when the server answers no commit), for the PASS line."""
    try:
        value = json.loads(answer.body)
        return " · ".join(str(v) for v in (value.get("server_version"), value.get("commit")) if v)
    except (ValueError, AttributeError):
        return ""


def check_issuer(answer: Answer, base: str) -> str | None:
    if answer.status != 200:
        return f"status {answer.status}, expected 200"
    try:
        issuer = json.loads(answer.body).get("issuer", "")
    except (ValueError, AttributeError):
        return "the answer is not a JSON object"
    if str(issuer).rstrip("/") != base.rstrip("/"):
        return f"issuer {issuer!r} is not {base!r}: DEVHUB_PUBLIC_URL must be exactly the public origin"
    return None


def check_mcp_unauthorized(answer: Answer) -> str | None:
    if answer.status != 401:
        return f"status {answer.status}, expected 401 without a token"
    challenge = answer.header("WWW-Authenticate") or ""
    return None if "resource_metadata" in challenge else "WWW-Authenticate has no resource_metadata"


def check_redirect(answer: Answer, host: str) -> str | None:
    if answer.status not in (301, 308):
        return f"http answered {answer.status}, expected a permanent redirect (301 or 308) to https"
    location = answer.header("Location") or ""
    parts = urlsplit(location)
    if parts.scheme != "https" or parts.hostname != host:
        return f"redirects to {location!r}, expected https://{host}/"
    return None


def check_closed_ports(host: str, ports: tuple[int, ...] = CLOSED_PORTS) -> str | None:
    open_ports = []
    for port in ports:
        try:
            with socket.create_connection((host, port), timeout=PORT_TIMEOUT_S):
                open_ports.append(port)
        except OSError:
            pass  # refused or timed out: closed from here
    return f"open from outside: {', '.join(map(str, open_ports))}" if open_ports else None


def run(target: Target, out=print, commit: str | None = None) -> int:  # type: ignore[no-untyped-def]
    """Runs every check against the target, prints one line each, returns the number of failures."""
    failures = 0

    def report(name: str, reason: str | None, skipped: str | None = None) -> None:
        nonlocal failures
        if skipped:
            out(f"SKIP  {name}: {skipped}")
        elif reason:
            failures += 1
            out(f"FAIL  {name}: {reason}")
        else:
            out(f"PASS  {name}")

    def get(name: str, path: str, **kwargs) -> Answer | None:  # type: ignore[no-untyped-def]
        try:
            return fetch(target.base + path, target.context, **kwargs)
        except OSError as error:
            report(name, f"no answer from {path} ({error})")
            return None

    home = get("1 home page", "/")
    if home:
        report("1 home page", check_home(home))
        report("2 security headers", check_headers(home, target.https))
    app = get("2 web app at /login", "/login")
    if app:
        report("2 web app at /login", check_app(app))
    for path in ("/api/health", "/api/ready"):
        answer = get(f"3 {path}", path)
        if answer:
            report(f"3 {path}", check_status(answer))
    meta = get("4 /api/v1/meta", "/api/v1/meta")
    if meta:
        label = meta_label(meta)
        report(f"4 /api/v1/meta{f' ({label})' if label else ''}", check_meta(meta, commit))
    oauth = get("5 OAuth issuer", "/.well-known/oauth-authorization-server")
    if oauth:
        report("5 OAuth issuer", check_issuer(oauth, target.base))
    mcp_headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    mcp = get("6 /mcp without a token", "/mcp", method="POST", data=b"{}", headers=mcp_headers)
    if mcp:
        report("6 /mcp without a token", check_mcp_unauthorized(mcp))
    if not target.https:
        report("7 http redirects to https", None, skipped="plain http target")
    else:
        try:
            plain = fetch(f"http://{target.host}/", None, follow=False)
            report("7 http redirects to https", check_redirect(plain, target.host))
        except OSError as error:
            report("7 http redirects to https", f"no answer on port 80 ({error})")
    if target.local:
        report("8 internal ports closed", None, skipped="localhost has its own services on these ports")
    else:
        report("8 internal ports closed", check_closed_ports(target.host))
    out("GREEN" if failures == 0 else f"RED: {failures} check(s) failed")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke test of a running dev-hub from outside.")
    parser.add_argument("url", help="base URL, e.g. https://dev-hub.cloud or http://localhost:8090")
    parser.add_argument("--insecure", action="store_true", help="skip TLS verification (https://localhost only)")
    parser.add_argument("--commit", help="fail unless the server answers this git commit (the one just deployed)")
    args = parser.parse_args(argv)
    try:
        target = parse_target(args.url, args.insecure)
    except UrlRefused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    print(f"dev-hub smoke test: {target.base}")
    return 0 if run(target, commit=args.commit) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
