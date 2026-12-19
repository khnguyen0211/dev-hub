"""Typed application errors. Each maps to one stable code and HTTP status; each states its cause and its fix
(ADR 0014, plan 005 D2.2).

Services raise these; the REST and MCP adapters map them, so a reason is written once. `fix` is a required keyword:
the type checker refuses an error that does not say what to do next. A refusal about one thing is
`X.of(CATALOG.problem(...))`; a refusal about several things is `X(cause, fix=..., problems=[...])`.
"""

from collections.abc import Sequence
from typing import Any, Self

from app.shared.problems import Problem


class AppError(Exception):
    code = "internal"
    status = 500

    def __init__(
        self,
        cause: str,
        *,
        fix: str,
        problems: Sequence[Problem] = (),
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(f"{cause} {fix}")
        self.cause = cause
        self.fix = fix
        self.problems = tuple(problems)
        self.details = dict(details or {})

    @classmethod
    def of(cls, problem: Problem, details: dict[str, Any] | None = None) -> Self:
        """A refusal about one thing: the problem's cause and fix, and the problem itself in `details.problems`."""
        return cls(problem.cause, fix=problem.fix, problems=[problem], details=details)

    @property
    def message(self) -> str:
        """Cause then fix, for clients older than 0.3.0 and for OAuth error descriptions."""
        return f"{self.cause} {self.fix}"

    def problem_dicts(self) -> list[dict[str, str]]:
        return [p.to_dict() for p in self.problems]

    def to_dict(self) -> dict[str, Any]:
        details = dict(self.details)
        if self.problems:
            details["problems"] = self.problem_dicts()
        return {"code": self.code, "message": self.message, "cause": self.cause, "fix": self.fix, "details": details}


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


# The fix of a server fault: the caller cannot correct anything, so it retries and, if needed, reports the id.
def retry_fix(request_id: str | None = None) -> str:
    tail = f" give the admin the request id {request_id}" if request_id else " tell the admin what you were doing"
    return f"Retry once; if it fails again,{tail}."
