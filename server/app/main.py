"""The ASGI app: REST routes under /api, the MCP server at /mcp, one process (ADR 0002, ADR 0006).

Run: `uvicorn app.main:create_app --factory`.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import install_error_handlers
from app.api.routes import builds_runs, connect, files, invitations, me, project_users, projects, system
from app.config import SERVER_VERSION, Settings, get_settings
from app.infra.blob_storage import LocalBlobStorage
from app.infra.clock import SystemClock
from app.infra.db import Database
from app.infra.jobs import start_jobs, stop_jobs
from app.infra.logging import RequestLogMiddleware, configure_logging
from app.infra.mail_senders import build_mail_sender
from app.infra.object_store_s3 import S3ObjectStore
from app.infra.rate_limit import RateLimits
from app.infra.request_context import RequestContextMiddleware
from app.mcp import tools_files, tools_runs
from app.mcp.server import build_mcp, mcp_http_app
from app.modules.devices import background as devices_background
from app.modules.mail.service import MailService
from app.modules.oauth import background as oauth_background
from app.modules.storage import background as storage_background
from app.modules.storage.remote_config import ConfigProblem, RemoteConfig, key_root, read_remote, read_tuning
from app.modules.storage.remote_guard import RemoteGuard
from app.modules.storage.service import StorageService
from app.services import AppContext, open_services
from app.shared.ports import Clock, ObjectStore

log = logging.getLogger("devhub.storage")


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


def build_storage(settings: Settings, db: Database, clock: Clock, remote: ObjectStore | None) -> StorageService:
    """Local disk plus the configured remote (plan 002). A wrong remote never stops the start: it is "down"
    with a config error, and files stay on the disk. `remote` replaces the configured one (tests)."""
    config = read_remote(settings)
    tuning = read_tuning(settings)
    for problem in tuning.problems:
        log.warning("storage setting ignored, default used", extra={"fields": {"problem": problem}})
    root, error = key_root(settings), None
    if isinstance(config, ConfigProblem):
        error = config.message
        log.warning("remote storage is not configured correctly", extra={"fields": {"problem": error}})
    elif isinstance(config, RemoteConfig):
        root = config.key_root
        if remote is None:
            try:
                remote = S3ObjectStore(
                    config.endpoint_url, config.region, config.bucket, config.access_key_id, config.secret_access_key
                )
            except Exception as exc:
                error = f"config: s3 client ({type(exc).__name__})"
                log.warning("remote storage client could not be built", extra={"fields": {"problem": error}})
    guard = RemoteGuard(remote, settings.storage_remote_name.strip(), error, tuning.min_upload_bytes_per_second)
    return StorageService(LocalBlobStorage(settings.data_dir), guard, db.sessions, root, tuning, clock)


def build_context(
    settings: Settings,
    remote: ObjectStore | None = None,
    clock: Clock | None = None,
    mail: MailService | None = None,
) -> AppContext:
    db = Database(settings.database_url)
    the_clock = clock or SystemClock()
    return AppContext(
        settings=settings,
        db=db,
        storage=build_storage(settings, db, the_clock, remote),
        clock=the_clock,
        rate_limits=RateLimits.default(settings.login_max_failures, settings.login_window_seconds),
        mail=mail or MailService(build_mail_sender(settings)),
    )


def create_app(ctx: AppContext | None = None) -> FastAPI:
    if ctx is None:  # build_context logs warnings (a wrong mail or storage setting): they need the JSON handler first
        configure_logging(get_settings().log_level)
    context = ctx or build_context(get_settings())
    configure_logging(context.settings.log_level)
    mcp = build_mcp(context)
    tools_files.register(mcp)
    tools_runs.register(mcp)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        jobs = start_jobs(
            [
                *storage_background.job_steps(context.storage),
                *devices_background.job_steps(lambda: open_services(context)),
                *oauth_background.job_steps(lambda: open_services(context)),
            ]
        )
        try:
            async with mcp.session_manager.run():
                yield
        finally:
            await stop_jobs(jobs)
            context.storage.guard.shutdown()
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
    for router in (
        system.public,
        system.router,
        me.router,
        invitations.public,
        invitations.router,
        connect.router,
        projects.router,
        project_users.router,
        files.router,
        builds_runs.router,
    ):
        app.include_router(router)
    app.include_router(system.api_fallback)  # unknown /api/* paths answer the JSON error, not the MCP mount
    app.mount("/", mcp_http_app(mcp))  # last: serves /mcp and the OAuth endpoints (D4.2)
    app.add_middleware(SecurityHeaders)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RequestLogMiddleware)
    return app
