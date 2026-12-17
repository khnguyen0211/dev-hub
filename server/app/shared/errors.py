"""Typed application errors. Each maps to one stable code and HTTP status (tech design D4.3).

Services raise these; the REST and MCP adapters map them, so a message is written once and says what to do.
"""

from typing import Any


class AppError(Exception):
    code = "internal"
    status = 500

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": self.details}


class Unauthenticated(AppError):
    code, status = "unauthenticated", 401


class Forbidden(AppError):
    code, status = "forbidden", 403


class NotFound(AppError):
    code, status = "not_found", 404


class InvalidInput(AppError):
    code, status = "invalid_input", 422


class PushRefused(AppError):
    code, status = "push_refused", 422


class Conflict(AppError):
    code, status = "conflict", 409


class TooLarge(AppError):
    code, status = "too_large", 413


class RateLimited(AppError):
    code, status = "rate_limited", 429


class StorageFailed(AppError):
    code, status = "storage_failed", 500


class Unavailable(AppError):
    code, status = "unavailable", 503


class StorageUnavailable(AppError):
    """A file kept only in the remote store, which cannot be reached now (plan 002). Nothing is lost."""

    code, status = "storage_unavailable", 503
