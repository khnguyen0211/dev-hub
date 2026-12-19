"""Public and user routes: health, readiness, meta, login, logout, session, me, storage status."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from app.api.deps import (
    PUBLIC_CHANGE,
    SESSION_COOKIE,
    ActorDep,
    ServicesDep,
    WebSessionDep,
    get_ctx,
    set_session_cookie,
    web_session_of,
)
from app.config import MIN_PLUGIN_VERSION, SERVER_VERSION
from app.infra.request_context import client_address
from app.modules.storage.schemas import StorageStatusOut
from app.modules.users.schemas import LoginIn, MeOut, SessionOut
from app.shared.errors import NotFound, Unavailable

public = APIRouter(tags=["system"])
router = APIRouter(prefix="/api/v1", tags=["users"])
NO_STORE = "no-store"  # who is signed in, with an e-mail: never kept by a cache
api_fallback = APIRouter(include_in_schema=False)


@api_fallback.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def unknown_api_path(rest: str) -> None:
    raise NotFound(f"There is no API endpoint /api/{rest}.", fix="Check the path against /api/docs.")


@public.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@public.get("/api/ready")
async def ready(services: ServicesDep) -> dict[str, str]:
    try:
        await services.ping()
    except Exception as exc:
        raise Unavailable(
            "The database is not reachable.", fix="Retry in a few seconds; the server is not ready yet."
        ) from exc
    return {"status": "ready"}


class MetaOut(BaseModel):
    """What a client needs before it signs in: versions, the MCP path and which code runs (plan 005 FR-16)."""

    server_version: str = Field(examples=["0.3.0"])
    min_plugin_version: str = Field(examples=["0.2.0"])
    mcp_path: str = Field(examples=["/mcp"])
    commit: str | None = Field(
        default=None, examples=["c650089"], description="The git commit this server was built from; null when unknown."
    )


@public.get("/api/v1/meta", response_model=MetaOut)
async def meta(request: Request) -> MetaOut:
    return MetaOut(
        server_version=SERVER_VERSION,
        min_plugin_version=MIN_PLUGIN_VERSION,
        mcp_path="/mcp",
        commit=get_ctx(request).settings.commit,
    )


@public.post("/api/v1/auth/login", response_model=MeOut, dependencies=PUBLIC_CHANGE)
async def login(data: LoginIn, response: Response, services: ServicesDep) -> MeOut:
    session_id, user = await services.users.login(data.email, data.password, client_address())
    set_session_cookie(response, services.ctx, session_id)
    return services.users.me(user)


@public.get("/api/v1/auth/session", response_model=SessionOut)
async def session(request: Request, response: Response, services: ServicesDep) -> SessionOut:
    """Who is signed in on this browser: the session cookie only, never a device token. Signed out or ended answers
    200 with no user, so a public page (join, connect) never logs a 401; `GET /me` keeps the 401 for devices. An
    ended session's cookie is cleared."""
    response.headers["Cache-Control"] = NO_STORE
    actor = await web_session_of(request, services)
    if actor is None and request.cookies.get(SESSION_COOKIE):
        response.delete_cookie(SESSION_COOKIE, path="/")
    return SessionOut(user=services.users.me(actor) if actor else None)


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response, actor: WebSessionDep, services: ServicesDep) -> None:
    cookie = request.cookies.get(SESSION_COOKIE)
    if cookie:
        await services.users.logout(cookie)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me", response_model=MeOut)
async def me(actor: ActorDep, response: Response, services: ServicesDep) -> MeOut:
    response.headers["Cache-Control"] = NO_STORE
    return services.users.me(actor)


@router.get("/storage", response_model=StorageStatusOut, tags=["storage"])
async def storage_status(actor: ActorDep, services: ServicesDep) -> StorageStatusOut:
    """Where files are kept: the server's disk, the remote bucket and its state (admin only)."""
    return await services.storage.status(actor)
