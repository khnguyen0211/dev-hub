"""Maps errors to the one JSON shape {"error": {code, message, details}} (tech design D4.3)."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.infra.database_down import RETRY_AFTER_SECONDS, describe, is_database_down
from app.infra.logging import request_id_var
from app.shared.errors import AppError

log = logging.getLogger("devhub.errors")


def _body(code: str, message: str, details: dict | None = None) -> dict:  # type: ignore[type-arg]
    return {"error": {"code": code, "message": message, "details": details or {}}}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(_body(exc.code, exc.message, exc.details), status_code=exc.status)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codes = {
            401: "unauthenticated",
            403: "forbidden",
            404: "not_found",
            405: "invalid_input",
            409: "conflict",
            413: "too_large",
            429: "rate_limited",
        }
        code = codes.get(exc.status_code, "invalid_input" if exc.status_code < 500 else "internal")
        return JSONResponse(_body(code, str(exc.detail)), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = [
            {"where": ".".join(str(p) for p in e.get("loc", ())), "message": e.get("msg", "")} for e in exc.errors()
        ][:20]
        return JSONResponse(
            _body("invalid_input", "Some input is not valid; see details.", {"problems": problems}), status_code=422
        )

    # Database and network errors are handled here (answered, not re-raised); `Exception` is the last resort.
    @app.exception_handler(DBAPIError)
    @app.exception_handler(PoolTimeout)
    @app.exception_handler(OSError)
    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception) -> JSONResponse:
        if is_database_down(exc):  # lost or unreachable, not an error the database answered (infra/database_down.py)
            log.error("database unavailable", extra={"fields": describe(exc)})
            return JSONResponse(
                _body("unavailable", "The database is not reachable; try again shortly."),
                status_code=503,
                headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
            )
        log.exception("unhandled error", extra={"fields": describe(exc)})
        rid = request_id_var.get()
        return JSONResponse(
            _body(
                "internal",
                f"Something failed on the server (request {rid}); try again or tell the admin this request id.",
            ),
            status_code=500,
        )
