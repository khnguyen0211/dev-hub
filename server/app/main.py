"""The ASGI app: REST routes under /api, the MCP server at /mcp, one process (ADR 0002, ADR 0006).

Run: `uvicorn app.main:create_app --factory`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import install_error_handlers
from app.api.routes import builds_runs, files, projects, system
from app.config import SERVER_VERSION, Settings, get_settings
from app.infra.blob_storage import LocalBlobStorage
from app.infra.clock import SystemClock
from app.infra.db import Database
from app.infra.logging import RequestLogMiddleware, configure_logging
from app.mcp import tools_files, tools_runs
from app.mcp.server import build_mcp, mcp_http_app
from app.modules.identity.limiter import LoginLimiter
from app.services import AppContext
from app.shared.ports import BlobStorage, Clock


class SecurityHeaders:
    """Headers every answer carries: no sniffing, no framing, no referrer leaks."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                headers += [
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"no-referrer"),
                ]
            await send(message)

        await self.app(scope, receive, with_headers if scope["type"] == "http" else send)


def build_context(settings: Settings, blobs: BlobStorage | None = None, clock: Clock | None = None) -> AppContext:
    return AppContext(
        settings=settings,
        db=Database(settings.database_url),
        blobs=blobs or LocalBlobStorage(settings.data_dir),
        clock=clock or SystemClock(),
        login_limiter=LoginLimiter(settings.login_max_failures, settings.login_window_seconds),
    )


def create_app(ctx: AppContext | None = None) -> FastAPI:
    context = ctx or build_context(get_settings())
    configure_logging(context.settings.log_level)
    mcp = build_mcp(context)
    tools_files.register(mcp)
    tools_runs.register(mcp)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp.session_manager.run():
            yield
        await context.db.dispose()

    app = FastAPI(
        title="dev-hub",
        version=SERVER_VERSION,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        description="Shared project files, builds and runs for developers and their agents.",
    )
    app.state.ctx = context
    install_error_handlers(app)
    for router in (system.public, system.router, projects.router, files.router, builds_runs.router):
        app.include_router(router)
    app.include_router(system.api_fallback)  # unknown /api/* paths answer the JSON error, not the MCP mount
    app.mount("/", mcp_http_app(mcp))  # last: serves /mcp and the OAuth resource metadata
    app.add_middleware(SecurityHeaders)
    app.add_middleware(RequestLogMiddleware)
    return app
