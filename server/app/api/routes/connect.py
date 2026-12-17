"""The connect page's routes: see, allow or deny a client's request (plan 003 D5.3). Web session only."""

from fastapi import APIRouter

from app.api.deps import ServicesDep, WebSessionDep
from app.modules.oauth.schemas import ConnectAllowIn, ConnectRedirectOut, ConnectViewOut

router = APIRouter(prefix="/api/v1/connect", tags=["connect"])


@router.get("/{request_id}", response_model=ConnectViewOut)
async def view_connect_request(request_id: str, actor: WebSessionDep, services: ServicesDep) -> ConnectViewOut:
    return await services.connect.view(actor, request_id)


@router.post("/{request_id}/allow", response_model=ConnectRedirectOut)
async def allow_connect_request(
    request_id: str, data: ConnectAllowIn, actor: WebSessionDep, services: ServicesDep
) -> ConnectRedirectOut:
    return await services.connect.allow(actor, request_id, data.device_name)


@router.post("/{request_id}/deny", response_model=ConnectRedirectOut)
async def deny_connect_request(request_id: str, actor: WebSessionDep, services: ServicesDep) -> ConnectRedirectOut:
    return await services.connect.deny(actor, request_id)
