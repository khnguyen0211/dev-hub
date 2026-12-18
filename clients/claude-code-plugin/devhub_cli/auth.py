"""Signing in and staying signed in: OAuth 2.1 authorization code with PKCE in the browser, then rotating tokens.

The tokens live in the credentials file only (`credentials.py`); no message, error or log of the CLI shows them.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import socket
import time
import webbrowser
from dataclasses import replace
from typing import Any
from urllib.parse import urlencode

from devhub_cli import credentials as store
from devhub_cli.config import CliError, check_url
from devhub_cli.credentials import Credentials
from devhub_cli.http import Client, request
from devhub_cli.loopback import CallbackListener
from devhub_cli.output import Out

RENEW_BEFORE_SECONDS = 60
OAUTH_TIMEOUT_SECONDS = 20  # below the 30 s after which another command takes over the renewal lock
SCOPE = "devhub"
DEVICE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")  # the server's rule (server/app/modules/devices/domain.py)


def device_name_of(host: str) -> str:
    """The computer's name as a device name the server accepts (`DEVICE_NAME`), or "" when none is left.

    Only a suggestion for the connect page (plan 003 D5.4): the user still confirms or changes it there.
    """
    name = re.sub(r"[^a-z0-9-]+", "-", host.split(".")[0].lower()).strip("-")
    return name[:63].rstrip("-")


def _again(url: str) -> str:
    return f"Run `devhub login {url}` again."


def _form(url: str, path: str, fields: dict[str, str]) -> tuple[int, dict[str, Any]]:
    return _call(url, "POST", path, urlencode(fields).encode(), "application/x-www-form-urlencoded")


def _call(url: str, method: str, path: str, body: bytes | None = None, content_type: str = "application/json"
          ) -> tuple[int, dict[str, Any]]:
    headers = {"Content-Type": content_type} if body is not None else {}
    response = request(url, method, path, body, headers, timeout=OAUTH_TIMEOUT_SECONDS)
    try:
        data = json.loads(response.read() or b"{}")
    except ValueError:
        data = {}
    return response.status, data if isinstance(data, dict) else {}


class Session:
    """The signed-in user's access token, renewed before it expires or when the server refuses it."""

    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials
        self.url = credentials.server

    def access_token(self) -> str:
        if self._credentials.access_expires_at - time.time() < RENEW_BEFORE_SECONDS:
            return self.renew(self._credentials.access_token)
        return self._credentials.access_token

    def renew(self, rejected: str) -> str:
        """A new access token in place of `rejected`. One command renews; the others take its result."""
        with store.renewal_lock():
            current = store.load()
            if current is None or current.server != self.url:
                raise CliError(f"Signed out meanwhile. {_again(self.url)}")
            if current.access_token == rejected:
                status, answer = _form(self.url, "/token", {
                    "grant_type": "refresh_token", "client_id": current.client_id,
                    "refresh_token": current.refresh_token})
                if status in (400, 401):
                    raise CliError(f"The sign-in expired or was revoked. {_again(self.url)}")
                current = _with_tokens(current, status, answer)
                store.save(current)
            self._credentials = current
        return current.access_token


def _with_tokens(credentials: Credentials, status: int, answer: dict[str, Any]) -> Credentials:
    try:
        if status != 200:
            raise ValueError(status)
        return replace(credentials, access_token=str(answer["access_token"]), refresh_token=str(answer["refresh_token"]),
                       access_expires_at=time.time() + float(answer["expires_in"]))
    except (KeyError, TypeError, ValueError):
        raise CliError(f"{credentials.server} did not hand out tokens (HTTP {status}). Try again.") from None


def open_session() -> Session:
    credentials = store.load()
    if credentials is None:
        raise CliError("Not signed in. Run `devhub login <url>` with the dev-hub address.", 2)
    return Session(credentials)


# ---- commands ---------------------------------------------------------------------------------------------
def cmd_login(out: Out, url: str, device: str | None, no_browser: bool) -> int:
    url = check_url(url)
    device = device.strip() if device is not None else None  # as the server does
    if device is not None and not DEVICE_NAME.match(device):  # before any request or browser (plan 003 I23)
        raise CliError(
            f"{device!r} is not a device name: use lowercase letters, digits and dashes, up to 63, e.g. dev-pc.", code=2
        )
    _check_issuer(url)
    known = _known_client(url, device)
    listener = CallbackListener(known.redirect_port if known else None)
    try:
        name = device or device_name_of(socket.gethostname())
        # The stored client may be used only with the exact address it registered.
        client_id = known.client_id if known and known.redirect_port == listener.port else _register(url, name, listener)
        verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(32)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        address = f"{url}/authorize?" + urlencode({
            "response_type": "code", "client_id": client_id, "redirect_uri": listener.redirect_uri, "scope": SCOPE,
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state, "resource": f"{url}/mcp"})
        if no_browser or not webbrowser.open(address):
            out.note(f"Open: {address}")
        else:
            out.note("Waiting for you to allow this device in the browser…")
        answer = listener.wait(state)
    finally:
        listener.close()
    if answer.get("error") == "access_denied":
        raise CliError("Denied in the browser; nothing was connected.")
    if "code" not in answer:
        raise CliError(f"The server did not sign this device in ({answer.get('error', 'no code')}). Try again.")
    status, tokens = _form(url, "/token", {
        "grant_type": "authorization_code", "client_id": client_id, "code": answer["code"], "code_verifier": verifier,
        "redirect_uri": listener.redirect_uri, "resource": f"{url}/mcp"})
    fresh = _with_tokens(Credentials(url, client_id, listener.port, "-", "-", 0.0, "-"), status, tokens)
    store.save(fresh)
    me = Client(Session(fresh)).get("/api/v1/me")
    store.save(replace(fresh, device=me["device"]["name"]))
    out.done(f"Signed in as {me['name']} @ {me['device']['name']}", _identity(url, me))
    return 0


def cmd_logout(out: Out) -> int:
    credentials = store.load()
    if credentials is None:
        out.done("Not signed in.", {"signed_out": False})
        return 0
    try:
        # The empty secret: the server's revocation handler wants the field from public clients too (D4.2).
        status, _ = _form(credentials.server, "/revoke", {
            "token": credentials.refresh_token, "client_id": credentials.client_id, "client_secret": ""})
        reached = status < 500
    except CliError:
        reached = False
    store.delete()
    if not reached:
        out.note(f"{credentials.server} did not confirm: revoke {credentials.device} under My devices on the web.")
    out.done(f"Signed out of {credentials.server}.", {"signed_out": True, "revoked": reached})
    return 0


def cmd_whoami(client: Client, out: Out) -> int:
    me = client.get("/api/v1/me")
    out.done(f"{me['name']} <{me['email']}> @ {me['device']['name']} on {client.url}", _identity(client.url, me))
    return 0


def _identity(url: str, me: dict[str, Any]) -> dict[str, Any]:
    return {"server": url, "name": me["name"], "email": me["email"], "device": me["device"]["name"]}


def _check_issuer(url: str) -> None:
    status, metadata = _call(url, "GET", "/.well-known/oauth-authorization-server")
    issuer = str(metadata.get("issuer", "")).rstrip("/")
    if status != 200 or not issuer:
        raise CliError(f"No dev-hub answers at {url} (HTTP {status}).", 2)
    if issuer != url:
        raise CliError(f"This dev-hub is served at {issuer}: run `devhub login {issuer}`.", 2)


def _known_client(url: str, device: str | None) -> Credentials | None:
    """The client of an earlier sign-in here, if the server still knows it (it forgets unused ones)."""
    try:
        stored = store.load()
    except CliError:
        return None  # a damaged file is replaced by this sign-in
    if stored is None or stored.server != url or (device and device != stored.device):
        return None
    status, _ = _form(url, "/token", {"grant_type": "refresh_token", "client_id": stored.client_id, "refresh_token": "-"})
    return None if status == 401 else stored  # 401 invalid_client; a known one answers 400 for the empty token


def _register(url: str, device: str, listener: CallbackListener) -> str:
    body = {"client_name": f"devhub CLI ({device})" if device else "devhub CLI", "redirect_uris": [listener.redirect_uri], "scope": SCOPE,
            "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
            "token_endpoint_auth_method": "none"}
    status, answer = _call(url, "POST", "/register", json.dumps(body).encode())
    if status != 201 or not isinstance(answer.get("client_id"), str):
        raise CliError(f"{url} did not register this CLI (HTTP {status}): {answer.get('error_description', 'try again')}")
    return str(answer["client_id"])
