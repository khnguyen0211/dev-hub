"""Structured JSON logs with a request id, and redaction so no token ever reaches a log line."""

import contextvars
import json
import logging
import re
import time
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
# Every secret of app/shared/secret_tokens.py, and the plan 001 token still found in old settings.
TOKEN_PATTERN = re.compile(r"\b(dh[akrqi]?)_(?:[0-9a-f]{8}_)?[A-Za-z0-9_-]{20,}")
# Links and connect requests travel in the path: the segment is a secret even when it is malformed.
SECRET_PATH = re.compile(r"/(join|connect)/[^/\s?]+")
BEARER_PATTERN = re.compile(r"(?i)(bearer\s+)\S+")
# The mail provider's API key (plan 008): `re_` and at least 16 more characters.
MAIL_KEY_PATTERN = re.compile(r"\bre_[A-Za-z0-9_]{16,}")


def redact(text: str) -> str:
    text = MAIL_KEY_PATTERN.sub("re_[redacted]", text)
    return BEARER_PATTERN.sub(r"\1[redacted]", TOKEN_PATTERN.sub(r"\1_[redacted]", text))


def redact_path(path: str) -> str:
    return redact(SECRET_PATH.sub(r"/\1/[redacted]", path))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get(),
            "message": redact(record.getMessage()),
        }
        extra = getattr(record, "fields", None)
        if isinstance(extra, dict):
            payload.update({k: redact(str(v)) for k, v in extra.items()})
        if record.exc_info:
            payload["error"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    # Uvicorn's access log prints raw request lines; our middleware logs requests instead.
    logging.getLogger("uvicorn.access").disabled = True


class RequestLogMiddleware:
    """Assigns a request id (or keeps X-Request-Id), logs method, path, status and duration."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.log = logging.getLogger("devhub.request")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        incoming = headers.get(b"x-request-id", b"").decode("latin-1")
        rid = incoming if re.fullmatch(r"[A-Za-z0-9-]{8,64}", incoming) else uuid.uuid4().hex[:16]
        token = request_id_var.set(rid)
        # Also in the scope: the last-resort error handler runs outside this middleware, after the variable is reset.
        scope.setdefault("state", {})["request_id"] = rid
        started, status = time.perf_counter(), 500

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message.setdefault("headers", []).append((b"x-request-id", rid.encode()))
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            self.log.info(
                "request",
                extra={
                    "fields": {
                        "method": scope["method"],
                        "path": redact_path(scope["path"]),
                        "status": status,
                        "ms": round((time.perf_counter() - started) * 1000, 1),
                    }
                },
            )
            request_id_var.reset(token)
