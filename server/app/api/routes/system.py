"""Public and identity routes: health, readiness, meta, login, logout, me, machines, storage status."""

from uuid import UUID

from fastapi import APIRouter, Request, Response

from app.api.deps import SESSION_COOKIE, ActorDep, ServicesDep, client_address
from app.config import MIN_PLUGIN_VERSION, SERVER_VERSION
from app.modules.identity.schemas import LoginIn, MachineIn, MachineOut, MachineWithToken, MeOut
from app.modules.storage.schemas import StorageStatusOut
from app.shared.actor import OwnerUser
from app.shared.errors import NotFound, Unavailable

public = APIRouter(tags=["system"])
router = APIRouter(prefix="/api/v1", tags=["identity"])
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


@public.post("/api/v1/auth/login", response_model=MeOut)
async def login(data: LoginIn, request: Request, response: Response, services: ServicesDep) -> MeOut:
    session_id, owner = await services.identity.login(data.email, data.password, client_address(request))
    settings = services.ctx.settings
    response.set_cookie(
        SESSION_COOKIE,
        session_id,
        max_age=settings.session_days * 86400,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )
    return MeOut(kind="user", name=owner.name, email=data.email.strip().lower(), workspace_role="owner")


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response, actor: ActorDep, services: ServicesDep) -> None:
    cookie = request.cookies.get(SESSION_COOKIE)
    if cookie:
        await services.identity.logout(cookie)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me", response_model=MeOut)
async def me(actor: ActorDep, services: ServicesDep) -> MeOut:
    if isinstance(actor, OwnerUser):
        return MeOut(
            kind="user", name=actor.name, email=await services.identity.owner_email(actor), workspace_role="owner"
        )
    return MeOut(kind="machine", name=actor.name, workspace_role=actor.workspace_role)


@router.get("/storage", response_model=StorageStatusOut, tags=["storage"])
async def storage_status(actor: ActorDep, services: ServicesDep) -> StorageStatusOut:
    """Where files are kept: the server's disk, the remote bucket and its state (owner only)."""
    return await services.storage.status(actor)


@router.get("/machines", response_model=list[MachineOut])
async def list_machines(actor: ActorDep, services: ServicesDep) -> list[MachineOut]:
    return await services.identity.list_machines(actor)


@router.post("/machines", response_model=MachineWithToken, status_code=201)
async def create_machine(data: MachineIn, actor: ActorDep, services: ServicesDep) -> MachineWithToken:
    return await services.identity.create_machine(actor, data.name, data.workspace_role)


@router.post("/machines/{machine_id}/rotate-token", response_model=MachineWithToken)
async def rotate_token(machine_id: UUID, actor: ActorDep, services: ServicesDep) -> MachineWithToken:
    return await services.identity.rotate_token(actor, machine_id)


@router.post("/machines/{machine_id}/revoke", response_model=MachineOut)
async def revoke_machine(machine_id: UUID, actor: ActorDep, services: ServicesDep) -> MachineOut:
    return await services.identity.revoke_machine(actor, machine_id)
