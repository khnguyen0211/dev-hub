"""Invitations of a project (its owners) and the public join link (whoever holds it)."""

from uuid import UUID

from fastapi import APIRouter, Response

from app.api.deps import PUBLIC_CHANGE, ActorDep, ServicesDep, WebSessionDep, set_session_cookie
from app.infra.request_context import client_address
from app.modules.invitations.schemas import InvitationIn, InvitationOut, InvitationWithLink, JoinIn, JoinPreviewOut
from app.modules.users.schemas import MeOut

router = APIRouter(prefix="/api/v1/projects", tags=["invitations"])
public = APIRouter(prefix="/api/v1/join", tags=["invitations"])


@router.get("/{project}/invitations", response_model=list[InvitationOut])
async def list_invitations(project: str, actor: ActorDep, services: ServicesDep) -> list[InvitationOut]:
    return await services.invitations.list_pending(actor, project)


@router.post("/{project}/invitations", response_model=InvitationWithLink, status_code=201)
async def invite(project: str, data: InvitationIn, actor: WebSessionDep, services: ServicesDep) -> InvitationWithLink:
    return await services.invitations.create(actor, project, data)


@router.post("/{project}/invitations/{invitation_id}/link", response_model=InvitationWithLink)
async def new_invitation_link(
    project: str, invitation_id: UUID, actor: WebSessionDep, services: ServicesDep
) -> InvitationWithLink:
    """A new link for a pending invitation; the old one stops working."""
    return await services.invitations.new_link(actor, project, invitation_id)


@router.delete("/{project}/invitations/{invitation_id}", status_code=204)
async def withdraw_invitation(project: str, invitation_id: UUID, actor: WebSessionDep, services: ServicesDep) -> None:
    await services.invitations.withdraw(actor, project, invitation_id)


@public.get("/{token}", response_model=JoinPreviewOut)
async def preview_invitation(token: str, services: ServicesDep) -> JoinPreviewOut:
    return await services.invitations.preview(token)


@public.post("/{token}", response_model=MeOut, dependencies=PUBLIC_CHANGE)
async def join(token: str, data: JoinIn, response: Response, services: ServicesDep) -> MeOut:
    """Creates the invited user, gives the role and signs in."""
    session_id, user = await services.invitations.join(token, data, client_address())
    set_session_cookie(response, services.ctx, session_id)
    return services.users.me(user)


@public.post("/{token}/decline", status_code=204, dependencies=PUBLIC_CHANGE)
async def decline_by_link(token: str, services: ServicesDep) -> None:
    await services.invitations.decline_by_link(token)
