"""The signed-in user's own things: invitations waiting for a decision, and connected devices."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import ActorDep, ServicesDep, WebSessionDep
from app.modules.devices.schemas import DeviceOut
from app.modules.invitations.schemas import MyInvitationOut
from app.modules.projects.schemas import ProjectOut

router = APIRouter(prefix="/api/v1/me", tags=["users"])


@router.get("/invitations", response_model=list[MyInvitationOut])
async def my_invitations(actor: ActorDep, services: ServicesDep) -> list[MyInvitationOut]:
    return await services.invitations.mine(actor)


@router.post("/invitations/{invitation_id}/accept", response_model=ProjectOut)
async def accept_invitation(invitation_id: UUID, actor: WebSessionDep, services: ServicesDep) -> ProjectOut:
    return await services.invitations.accept(actor, invitation_id)


@router.post("/invitations/{invitation_id}/decline", status_code=204)
async def decline_invitation(invitation_id: UUID, actor: WebSessionDep, services: ServicesDep) -> None:
    await services.invitations.decline(actor, invitation_id)


@router.get("/devices", response_model=list[DeviceOut])
async def my_devices(actor: ActorDep, services: ServicesDep) -> list[DeviceOut]:
    return await services.devices.list_mine(actor)


@router.post("/devices/{device_id}/revoke", response_model=DeviceOut)
async def revoke_device(device_id: UUID, actor: WebSessionDep, services: ServicesDep) -> DeviceOut:
    """Ends every token of the device at once; what it pushed stays."""
    return await services.devices.revoke(actor, device_id)
