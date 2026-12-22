"""HTTP client for the dev-hub REST API (`/api/v1`), standard library only.

Uploads are streamed multipart bodies with a precomputed Content-Length, so a 2 GB build is never held in
memory. Downloads are streamed to a temporary file, hashed while written and moved into place only when the
SHA-256 matches. Errors from the server (`{"error": {code, message, cause, fix, details}}`) become `ApiError`.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import ssl
import sys
import time
import uuid
from collections.abc import Callable, Generator, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, TypeVar
from urllib.parse import quote, urlencode, urlsplit

from devhub_cli import __version__
from devhub_cli.config import CliError

T = TypeVar("T")
CHUNK = 1024 * 1024
TIMEOUT_SECONDS = 600

MAX_PROBLEM_LINES = 20
PAUSES = (2.0, 10.0)  # seconds before the second and the third try
MAX_PAUSE = 60.0
TRY_AGAIN = (502, 503, 504)  # the proxy or the database is away; nothing says the request is wrong


class Unreachable(CliError):
    """No answer: the server cannot be reached, or the connection broke. The request may have been carried out."""


class ApiError(CliError):
    """A refusal from the server: its cause, its fix and its problems (ADR 0014). A server older than 0.3.0 sends only
    `message`, which then stands as the cause and carries its own advice."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
        cause: str | None = None,
        fix: str | None = None,
    ) -> None:
        self.status = status
        self.error_code = code
        self.details = details or {}
        self.cause = cause or message
        self.fix = fix
        listed = self.details.get("problems")
        self.problems: list[dict[str, Any]] = [p for p in listed if isinstance(p, dict)] if isinstance(listed, list) else []
        self.hints: list[str] = []  # advice the CLI adds for its own commands (e.g. `devhub pull`)
        super().__init__(f"{self.cause} ({code}, HTTP {status})")

    def lines(self) -> list[str]:
        """The cause with code and status, `fix:`, one line per problem (at most 20), then the CLI's hints."""
        lines = [str(self)]
        if self.fix:
            lines.append(f"fix:   {self.fix}")
        for problem in self.problems[:MAX_PROBLEM_LINES]:
            where = f"{problem.get('path')} " if problem.get("path") else ""
            fix = f" → {problem['fix']}" if problem.get("fix") else ""
            lines.append(f"  - {where}[{problem.get('code')}]: {problem.get('message')}{fix}")
        if len(self.problems) > MAX_PROBLEM_LINES:
            lines.append(f"  … and {len(self.problems) - MAX_PROBLEM_LINES} more")
        return lines + self.hints

    def data(self) -> dict[str, Any]:
        """What `--json` carries next to the error text."""
        return {"code": self.error_code, "status": self.status, "cause": self.cause, "fix": self.fix,
                "problems": self.problems, "details": self.details}


@dataclass(frozen=True)
class Upload:
    """One file part: the name the server stores and the local file it streams from."""

    field: str
    filename: str
    path: Path


def segment(value: str) -> str:
    """Quote one path segment of a URL (project names, versions, file names)."""
    return quote(value, safe="")


class TokenSource(Protocol):
    """Who calls: the server's address and a token, renewed when the server refuses it (`auth.Session`)."""

    url: str

    def access_token(self) -> str: ...

    def renew(self, rejected: str) -> str: ...


def request(url: str, method: str, path: str, body: Any, headers: dict[str, str], timeout: float = TIMEOUT_SECONDS
            ) -> http.client.HTTPResponse:
    """One request on its own connection; redirects are not followed, so a token never goes to another address."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    connection = (
        http.client.HTTPSConnection(host, parts.port, timeout=timeout, context=ssl.create_default_context())
        if parts.scheme == "https" else http.client.HTTPConnection(host, parts.port, timeout=timeout))
    try:
        try:
            connection.request(method, parts.path.rstrip("/") + path, body=body, headers={
                "User-Agent": f"devhub-cli/{__version__}", "Accept": "application/json", **headers})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # The server may refuse an upload before its end and close: its answer says more than the broken pipe.
            return connection.getresponse()
        return connection.getresponse()
    except (OSError, http.client.HTTPException) as exc:
        connection.close()
        raise Unreachable(f"Cannot reach {url}: {exc}") from exc


def _read(response: http.client.HTTPResponse, size: int | None = None) -> bytes:
    """Bytes of an answer; a connection that breaks while they come is `Unreachable`, like one that breaks before."""
    try:
        return response.read(size)
    except (OSError, http.client.HTTPException) as exc:
        raise Unreachable(f"The connection broke while the answer came: {exc}") from exc


def _pause(response: http.client.HTTPResponse, usual: float) -> float:
    """`Retry-After` in seconds when the server names it, at most a minute."""
    given = response.getheader("Retry-After") or ""
    return min(float(given), MAX_PAUSE) if given.isdigit() else usual


class Client:
    def __init__(self, session: TokenSource, sleep: Callable[[float], None] = time.sleep) -> None:
        self.session = session
        self.url = session.url
        self.sleep = sleep

    # -- plumbing -------------------------------------------------------------------------------------------
    def _url(self, path: str, query: dict[str, Any] | None = None) -> str:
        clean = {k: _query_value(v) for k, v in (query or {}).items() if v is not None}
        return path + (("?" + urlencode(clean)) if clean else "")

    def _send(self, method: str, url: str, body: Callable[[], Any] | None = None, headers: dict[str, str] | None = None
              ) -> http.client.HTTPResponse:
        """`body` makes the content anew for each try: a refused token is renewed and the request sent once more."""
        token = self.session.access_token()
        for last in (False, True):
            content = body() if body else None
            try:
                response = request(self.url, method, url, content, {"Authorization": f"Bearer {token}", **(headers or {})})
            finally:
                if isinstance(content, Generator):
                    content.close()  # an upload that broke off must not keep its file open
            if response.status != 401 or last:
                return response
            response.close()
            token = self.session.renew(token)
        raise AssertionError("unreachable")

    def _again(self, send: Callable[[], http.client.HTTPResponse], receive: Callable[[http.client.HTTPResponse], T]) -> T:
        """Sends and reads the answer, up to three times when the connection breaks or the server is away. Only for a
        request that may be carried out twice: a read, or an upload with a `client_key`."""
        for number, usual in enumerate((*PAUSES, None), start=2):
            try:
                response = send()
                if response.status not in TRY_AGAIN or usual is None:
                    return receive(response)
                reason, pause = f"the server answered {response.status}", _pause(response, usual)
                response.close()
            except Unreachable:
                if usual is None:
                    raise
                reason, pause = "connection lost", usual
            print(f"{reason}, trying again ({number} of {len(PAUSES) + 1})…", file=sys.stderr)
            self.sleep(pause)
        raise AssertionError("unreachable")

    def _json(self, response: http.client.HTTPResponse) -> Any:
        raw = _read(response)
        if response.status >= 400:
            raise _api_error(response.status, raw)
        if response.status == 204 or not raw:
            return None
        return json.loads(raw)

    # -- JSON calls ----------------------------------------------------------------------------------------
    def get(self, route: str, /, **query: Any) -> Any:  # positional-only: `path` may be a query key
        return self._again(lambda: self._send("GET", self._url(route, query)), self._json)

    def post(self, path: str, payload: dict[str, Any]) -> Any:
        """Sent once: these requests carry no key, so a second one could do the thing twice."""
        body = json.dumps(payload).encode()
        return self._json(self._send("POST", self._url(path), lambda: body, {"Content-Type": "application/json"}))

    def multipart(self, path: str, field: str, meta: dict[str, Any], uploads: list[Upload]) -> Any:
        boundary = "devhub-" + uuid.uuid4().hex
        meta_bytes = json.dumps(meta).encode()
        length, _ = _multipart_body(boundary, field, meta_bytes, uploads)
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}", "Content-Length": str(length)}
        return self._again(lambda: self._send(
            "POST", self._url(path), lambda: _multipart_body(boundary, field, meta_bytes, uploads)[1], headers), self._json)

    # -- downloads -----------------------------------------------------------------------------------------
    def download(self, route: str, target: Path, expected_sha256: str | None, /, **query: Any) -> str:
        """Stream a download into `target`; returns its SHA-256. A mismatch removes the file and raises."""
        return self._again(lambda: self._send("GET", self._url(route, query)),
                           lambda response: self._save(response, target, expected_sha256))

    def _save(self, response: http.client.HTTPResponse, target: Path, expected_sha256: str | None) -> str:
        if response.status >= 400:
            raise _api_error(response.status, _read(response))
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + ".devhub-part")
        digest = hashlib.sha256()
        try:
            with temp.open("wb") as handle:
                while chunk := _read(response, CHUNK):
                    digest.update(chunk)
                    handle.write(chunk)
            if response.length:  # read(size) answers a short body like a complete one
                raise Unreachable(f"The connection broke with {response.length} bytes of {target.name} still to come.")
            actual = digest.hexdigest()
            if expected_sha256 and actual != expected_sha256:
                raise CliError(f"SHA-256 mismatch for {target.name}: expected {expected_sha256}, got {actual}. "
                               "The file was not kept; retry, and tell the owner if it repeats.")
            os.replace(temp, target)
            return actual
        finally:
            response.close()  # one connection per request: release the socket before the next file
            if temp.exists():
                temp.unlink()


def _query_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _api_error(status: int, raw: bytes) -> ApiError:
    try:
        error = json.loads(raw)["error"]
        return ApiError(
            status,
            str(error.get("code")),
            str(error.get("message")),
            error.get("details") or {},
            error.get("cause") or None,
            error.get("fix") or None,
        )
    except (ValueError, KeyError, TypeError):
        text = raw.decode("utf-8", "replace").strip()[:300]
        return ApiError(status, "http_error", text or "The server answered with an error")


def _part_header(boundary: str, field: str, filename: str | None, content_type: str) -> bytes:
    disposition = f'form-data; name="{field}"'
    if filename is not None:
        safe = filename.replace('"', "_").replace("\r", "_").replace("\n", "_")
        disposition += f'; filename="{safe}"'
    return (f"--{boundary}\r\nContent-Disposition: {disposition}\r\n"
            f"Content-Type: {content_type}\r\n\r\n").encode()


def _multipart_body(boundary: str, field: str, meta: bytes, uploads: list[Upload]) -> tuple[int, Iterator[bytes]]:
    head = _part_header(boundary, field, None, "application/json") + meta + b"\r\n"
    headers = [_part_header(boundary, u.field, u.filename, "application/octet-stream") for u in uploads]
    tail = f"--{boundary}--\r\n".encode()
    length = len(head) + len(tail) + sum(len(h) + u.path.stat().st_size + 2 for h, u in zip(headers, uploads))

    def chunks() -> Iterator[bytes]:
        yield head
        for header, upload in zip(headers, uploads):
            yield header
            with upload.path.open("rb") as handle:
                while chunk := handle.read(CHUNK):
                    yield chunk
            yield b"\r\n"
        yield tail

    return length, chunks()
