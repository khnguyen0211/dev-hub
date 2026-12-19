"""Maps errors to the one JSON shape {"error": {code, message, cause, fix, details}} (ADR 0014, plan 005 D4.1).

Every answer states its cause and its fix; `message` (cause then fix) stays for clients older than 0.3.0, and
validation problems keep `where` next to `path`.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.infra.database_down import RETRY_AFTER_SECONDS, describe, is_database_down
from app.infra.logging import request_id_var
from app.shared.errors import AppError, retry_fix
from app.shared.problems import Problem, validation_problems

log = logging.getLogger("devhub.errors")

HTTP_CODES = {
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "invalid_input",
    409: "conflict",
    413: "too_large",
    429: "rate_limited",
}
ROUTE_FIX = "Check the method and path against /api/openapi.json."
DATABASE_DOWN = "The database is not reachable right now; nothing was changed."
SERVER_FAILED = "The server failed while handling this request; nothing is known to be changed."


def error_body(
    code: str, cause: str, fix: str, problems: list[Problem] | None = None, details: dict[str, Any] | None = None
) -> dict[str, Any]:
    body_details = dict(details or {})
    if problems:
        body_details["problems"] = [p.to_dict() for p in problems]
    return {"error": {"code": code, "message": f"{cause} {fix}", "cause": cause, "fix": fix, "details": body_details}}


def _http_cause(exc: StarletteHTTPException) -> str:
    if exc.status_code == 404:
        return "No route answers this path."
    if exc.status_code == 405:
        return "This path does not take this method."
    detail = str(exc.detail).strip()
    return detail if detail.endswith(".") else f"{detail}."


def _request_id(request: Request) -> str | None:
    """The id RequestLogMiddleware gave the request; the scope keeps it for handlers that run outside it."""
    current = request_id_var.get()  # "-" outside a request
    return current if current != "-" else getattr(request.state, "request_id", None)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse({"error": exc.to_dict()}, status_code=exc.status)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_CODES.get(exc.status_code, "invalid_input" if exc.status_code < 500 else "internal")
        if exc.status_code in (404, 405):
            fix = ROUTE_FIX
        elif exc.status_code < 500:
            fix = "Correct the request as the cause says and send it again."
        else:
            fix = retry_fix(_request_id(request))
        return JSONResponse(error_body(code, _http_cause(exc), fix), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = validation_problems(list(exc.errors()))
        cause = f"{len(problems)} field(s) are not valid."
        fix = "Correct each field in details.problems as its message says and send the request again."
        return JSONResponse(error_body("invalid_input", cause, fix, problems), status_code=422)

    # Database and network errors are handled here (answered, not re-raised); `Exception` is the last resort.
    @app.exception_handler(DBAPIError)
    @app.exception_handler(PoolTimeout)
    @app.exception_handler(OSError)
    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception) -> JSONResponse:
        if is_database_down(exc):  # lost or unreachable, not an error the database answered (infra/database_down.py)
            log.error("database unavailable", extra={"fields": describe(exc)})
            return JSONResponse(
                error_body("unavailable", DATABASE_DOWN, f"Retry after {RETRY_AFTER_SECONDS} seconds."),
                status_code=503,
                headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
            )
        request_id = _request_id(request)
        log.exception("unhandled error", extra={"fields": {**describe(exc), "request": request_id}})
        return JSONResponse(error_body("internal", SERVER_FAILED, retry_fix(request_id)), status_code=500)
