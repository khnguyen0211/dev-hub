"""Invitation use cases: an owner offers an e-mail a role; its user decides, or joins from the link (D5.1, D5.2).

Every decision locks the invitation first, so it is decided once. Whoever holds a link is trusted to own its e-mail
(owner, requirements §9.5).
"""

import logging
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.invitations import domain
from app.modules.invitations.mail_content import build_invitation_mail
from app.modules.invitations.models import Invitation
from app.modules.invitations.repository import PENDING, InvitationsRepository, NewInvitation
from app.modules.invitations.schemas import (
    InvitationIn,
    InvitationOut,
    InvitationWithLink,
    JoinIn,
    JoinPreviewOut,
    MyInvitationOut,
)
from app.modules.projects.domain import Permission
from app.modules.projects.project_users import ProjectUsersService
from app.modules.projects.schemas import ProjectInfo, ProjectOut, ProjectRef
from app.modules.projects.service import ProjectsService
from app.modules.users.domain import normalize_email
from app.modules.users.service import UsersService
from app.shared.actor import UserActor, require_web_session
from app.shared.errors import Conflict, NotFound, RateLimited
from app.shared.ports import MailStatus

if TYPE_CHECKING:
    from app.services import AppContext

log = logging.getLogger("devhub.invitations")
CLOSED = {"reason": "invitation_closed"}
NO_LONGER_VALID = "This invitation is no longer valid (accepted, declined, withdrawn, replaced or expired)."
NEW_LINK = "Ask a project owner for a new invitation link."


class InvitationsService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        project_users: ProjectUsersService,
        users: UsersService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.project_users = project_users
        self.users = users
        self.activity = activity
        self.repo = InvitationsRepository(session)

    # ---- the project owner ----------------------------------------------------------------------
    async def create(self, actor: UserActor, project: str, data: InvitationIn) -> InvitationWithLink:
        require_web_session(actor, "Inviting a user")
        ref = await self.projects.require(actor, project, Permission.MANAGE_USERS)
        email = normalize_email(data.email)
        user = await self.users.user_by_email(email)
        if user is not None and await self.project_users.has_role(ref.id, user.id):
            raise Conflict(
                f"{email} already has a role in {ref.name}.",
                fix="Change that user's role in the Users panel instead of inviting again.",
                details={"reason": "already_in_project"},
            )
        now, link = self.ctx.clock.now(), domain.new_link_token()
        row = await self.repo.insert(
            NewInvitation(
                project_id=ref.id,
                email=email,
                role=data.role,
                invited_by=actor.user_id,
                invited_by_name=actor.name,
                token_hash=link.hash,
                created_at=now,
                expires_at=now + domain.INVITATION_TTL,
            )
        )
        if row is None:
            raise Conflict(
                f"{email} has a pending invitation to {ref.name}.",
                fix="Take a new link for that invitation in the pending list, or withdraw it first.",
                details={"reason": "invitation_pending"},
            )
        self.activity.record(actor, ref.id, "invite", "users", f"invited {email} as {data.role}")
        await self.session.commit()
        status = await self._mail(row, ref.name, actor, link.plain)
        return InvitationWithLink(invitation=_out(row), link=self._link(link.plain), mail_status=status)

    async def list_pending(self, actor: UserActor, project: str) -> list[InvitationOut]:
        """Expired ones stay in the list: the owner takes a new link or withdraws them."""
        ref = await self.projects.require(actor, project)
        return [_out(i) for i in await self.repo.pending_of_project(ref.id)]

    async def new_link(self, actor: UserActor, project: str, invitation_id: UUID) -> InvitationWithLink:
        """Replaces the link (the old one stops working) and starts its 7 days again."""
        ref, row = await self._managed(actor, project, invitation_id, "Taking a new invitation link")
        now, link = self.ctx.clock.now(), domain.new_link_token()
        self.repo.replace_link(row, link.hash, now, now + domain.INVITATION_TTL)
        self.activity.record(actor, ref.id, "new_invitation_link", "users", f"new link for {row.email}")
        await self.session.commit()
        status = await self._mail(row, ref.name, actor, link.plain)
        return InvitationWithLink(invitation=_out(row), link=self._link(link.plain), mail_status=status)

    async def withdraw(self, actor: UserActor, project: str, invitation_id: UUID) -> None:
        ref, row = await self._managed(actor, project, invitation_id, "Withdrawing an invitation")
        self.repo.decide(row, "withdrawn", self.ctx.clock.now())
        self.activity.record(actor, ref.id, "withdraw_invitation", "users", f"withdrew the invitation of {row.email}")
        await self.session.commit()

    # ---- the invited user, signed in ------------------------------------------------------------
    async def mine(self, actor: UserActor) -> list[MyInvitationOut]:
        rows = await self.repo.open_for_email(actor.email, self.ctx.clock.now())
        ids = [r.project_id for r in rows]
        projects, counts = await self.projects.infos(ids), await self.project_users.counts(ids)
        return [
            MyInvitationOut(
                id=r.id,
                project=projects[r.project_id].name,
                project_users=counts.get(r.project_id, 0),
                invited_by=r.invited_by_name,
                role=r.role,
                expires_at=r.expires_at,
            )
            for r in rows
        ]

    async def accept(self, actor: UserActor, invitation_id: UUID) -> ProjectOut:
        row = await self._for_me(actor, invitation_id, "Accepting an invitation")
        project = await self._project(row)
        await self._take_role(row, actor)
        await self.session.commit()
        return await self.projects.get(actor, project.name)

    async def decline(self, actor: UserActor, invitation_id: UUID) -> None:
        row = await self._for_me(actor, invitation_id, "Declining an invitation")
        self.repo.decide(row, "declined", self.ctx.clock.now())
        self.activity.record(actor, row.project_id, "decline_invitation", "users", f"{row.email} declined")
        await self.session.commit()

    # ---- the link, not signed in ----------------------------------------------------------------
    async def preview(self, token: str) -> JoinPreviewOut:
        token_hash = domain.link_token_hash(token)
        row = await self.repo.by_token(token_hash) if token_hash else None
        if row is None:
            raise NotFound(NO_LONGER_VALID, fix=NEW_LINK, details=CLOSED)
        return JoinPreviewOut(
            project=(await self._project(row)).name,
            invited_by=row.invited_by_name,
            email=row.email,
            role=row.role,
            expires_at=row.expires_at,
            state=domain.state_of(row.state, row.expires_at, self.ctx.clock.now()),
            has_user=await self.users.user_by_email(row.email) is not None,
        )

    async def join(self, token: str, data: JoinIn, address: str) -> tuple[str, UserActor]:
        """Creates the user of the invitation's e-mail, gives the role and starts a web session, in one commit."""
        if not self.ctx.rate_limits.join.hit(address):
            raise RateLimited("Too many attempts to join from this address.", fix="Wait ten minutes and try again.")
        row = await self._by_link(token)
        if not self._is_open(row):
            raise Conflict(NO_LONGER_VALID, fix=NEW_LINK, details=CLOSED)
        if await self.users.user_by_email(row.email) is not None:
            raise Conflict(
                "A user with this e-mail exists already.",
                fix="Sign in as that user to accept the invitation.",
                details={"reason": "has_account"},
            )
        project = await self._project(row)
        user = await self.users.create_user(project.workspace_id, row.email, data.display_name, data.password)
        actor = user.acting()
        await self._take_role(row, actor)
        session_id = await self.users.start_session(user.id)
        await self.session.commit()
        return session_id, actor

    async def decline_by_link(self, token: str) -> None:
        row = await self._by_link(token)
        if not self._is_open(row):
            raise NotFound(NO_LONGER_VALID, fix=NEW_LINK, details=CLOSED)
        self.repo.decide(row, "declined", self.ctx.clock.now())
        project = await self._project(row)
        self.activity.record_visitor(
            project.workspace_id, project.id, row.email, "decline_invitation", "users", f"{row.email} declined"
        )
        await self.session.commit()

    # ---- helpers --------------------------------------------------------------------------------
    async def _managed(
        self, actor: UserActor, project: str, invitation_id: UUID, action: str
    ) -> tuple[ProjectRef, Invitation]:
        """A pending invitation of a project the actor owns, locked."""
        require_web_session(actor, action)
        ref = await self.projects.require(actor, project, Permission.MANAGE_USERS)
        row = await self.repo.lock(invitation_id)
        if row is None or row.project_id != ref.id or row.state != PENDING:
            raise NotFound(
                "This invitation is not pending any more.",
                fix="Reload the pending invitations; invite the e-mail again if needed.",
                details=CLOSED,
            )
        return ref, row

    async def _for_me(self, actor: UserActor, invitation_id: UUID, action: str) -> Invitation:
        """An open invitation of the actor's own e-mail, locked; another's answers like a closed one."""
        require_web_session(actor, action)
        row = await self.repo.lock(invitation_id)
        if row is None or row.email != actor.email or not self._is_open(row):
            raise NotFound(NO_LONGER_VALID, fix=NEW_LINK, details=CLOSED)
        return row

    async def _by_link(self, token: str) -> Invitation:
        token_hash = domain.link_token_hash(token)
        row = await self.repo.lock_by_token(token_hash) if token_hash else None
        if row is None:
            raise NotFound(NO_LONGER_VALID, fix=NEW_LINK, details=CLOSED)
        return row

    async def _project(self, row: Invitation) -> ProjectInfo:
        return (await self.projects.infos([row.project_id]))[row.project_id]

    def _is_open(self, row: Invitation) -> bool:
        return domain.state_of(row.state, row.expires_at, self.ctx.clock.now()) == "open"

    async def _take_role(self, row: Invitation, actor: UserActor) -> None:
        """In the caller's transaction: the role, the decision and its activity. A role held already stays."""
        added = await self.project_users.add(row.project_id, actor.user_id, row.role)
        self.repo.decide(row, "accepted", self.ctx.clock.now())
        if added:
            self.activity.record(actor, row.project_id, "join_project", "users", f"{actor.name} joined as {row.role}")

    async def _mail(self, row: Invitation, project_name: str, actor: UserActor, link_plain: str) -> MailStatus:
        """After the commit: e-mail the link through ctx.mail (plan 008). The invitation is saved whatever happens
        here, so nothing in this method may raise: a failure is the status `failed`, shown on the web as a toast."""
        if not self.ctx.mail.enabled:
            return "off"
        try:
            message = build_invitation_mail(
                to=row.email,
                inviter_name=actor.name,
                inviter_email=actor.email,
                project=project_name,
                role=row.role,
                link=self._link(link_plain),
                expires_at=row.expires_at,
            )
            return await self.ctx.mail.send(message)
        except Exception:
            log.exception("invitation mail could not be built or sent")
            return "failed"

    def _link(self, token: str) -> str:
        return f"{self.ctx.settings.base_url}/join/{token}"


def _out(row: Invitation) -> InvitationOut:
    return InvitationOut(
        id=row.id,
        email=row.email,
        role=row.role,
        invited_by=row.invited_by_name,
        created_at=row.created_at,
        expires_at=row.expires_at,
    )
