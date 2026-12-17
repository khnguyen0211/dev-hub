"""Public and user routes: health, readiness, meta, login, logout, me, storage status."""

from fastapi import APIRouter, Request, Response

from app.api.deps import (
    PUBLIC_CHANGE,
    SESSION_COOKIE,
    ActorDep,
    ServicesDep,
    WebSessionDep,
    set_session_cookie,
)
from app.config import MIN_PLUGIN_VERSION, SERVER_VERSION
from app.infra.request_context import client_address
from app.modules.storage.schemas import StorageStatusOut
from app.modules.users.schemas import LoginIn, MeOut
from app.shared.errors import NotFound, Unavailable

public = APIRouter(tags=["system"])
router = APIRouter(prefix="/api/v1", tags=["users"])
api_fallback = APIRouter(include_in_schema=False)


@api_fallback.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def unknown_api_path(rest: str) -> None:
    raise NotFound(f"There is no API endpoint /api/{rest}; see /api/docs.")


@public.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@public.get("/api/ready")
async def ready(services: ServicesDep) -> dict[str, str]:
    try:
        await services.ping()
    except Exception as exc:
        raise Unavailable("The database is not reachable.") from exc
    return {"status": "ready"}


@public.get("/api/v1/meta")
async def meta() -> dict[str, str]:
    return {"server_version": SERVER_VERSION, "min_plugin_version": MIN_PLUGIN_VERSION, "mcp_path": "/mcp"}


@public.post("/api/v1/auth/login", response_model=MeOut, dependencies=PUBLIC_CHANGE)
async def login(data: LoginIn, response: Response, services: ServicesDep) -> MeOut:
    session_id, user = await services.users.login(data.email, data.password, client_address())
    set_session_cookie(response, services.ctx, session_id)
    return services.users.me(user)


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response, actor: WebSessionDep, services: ServicesDep) -> None:
    cookie = request.cookies.get(SESSION_COOKIE)
    if cookie:
        await services.users.logout(cookie)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me", response_model=MeOut)
async def me(actor: ActorDep, services: ServicesDep) -> MeOut:
    return services.users.me(actor)


@router.get("/storage", response_model=StorageStatusOut, tags=["storage"])
async def storage_status(actor: ActorDep, services: ServicesDep) -> StorageStatusOut:
    """Where files are kept: the server's disk, the remote bucket and its state (admin only)."""
    return await services.storage.status(actor)
