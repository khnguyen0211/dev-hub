"""Queries and rows of the invitations module (ADR 0007). Callers pass a project id already checked."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import insert_or_conflict
from app.modules.invitations.models import Invitation

PENDING = "pending"


@dataclass(frozen=True, slots=True)
class NewInvitation:
    project_id: UUID
    email: str
    role: str
    invited_by: UUID
    invited_by_name: str
    token_hash: str
    created_at: datetime
    expires_at: datetime


class InvitationsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def insert(self, new: NewInvitation) -> Invitation | None:
        """In the caller's transaction: the row, or None when the project has a pending one for this e-mail."""

        async def write() -> Invitation:
            row = Invitation(
                project_id=new.project_id,
                email=new.email,
                role=new.role,
                invited_by=new.invited_by,
                invited_by_name=new.invited_by_name,
                token_hash=new.token_hash,
                state=PENDING,
                created_at=new.created_at,
                link_created_at=new.created_at,
                expires_at=new.expires_at,
            )
            self.session.add(row)
            await self.session.flush()
            return row

        return await insert_or_conflict(self.session, write)

    async def pending_of_project(self, project_id: UUID) -> list[Invitation]:
        query = (
            select(Invitation)
            .where(Invitation.project_id == project_id, Invitation.state == PENDING)
            .order_by(Invitation.created_at.desc())
        )
        return list((await self.session.scalars(query)).all())

    async def open_for_email(self, email: str, now: datetime) -> list[Invitation]:
        query = (
            select(Invitation)
            .where(Invitation.email == email, Invitation.state == PENDING, Invitation.expires_at > now)
            .order_by(Invitation.created_at.desc())
        )
        return list((await self.session.scalars(query)).all())

    async def by_token(self, token_hash: str) -> Invitation | None:
        return await self.session.scalar(select(Invitation).where(Invitation.token_hash == token_hash))

    async def lock(self, invitation_id: UUID) -> Invitation | None:
        """In the caller's transaction: the row, locked and read after the wait, so one decision wins."""
        return await self._locked(Invitation.id == invitation_id)

    async def lock_by_token(self, token_hash: str) -> Invitation | None:
        """In the caller's transaction: as `lock`, found by its link."""
        return await self._locked(Invitation.token_hash == token_hash)

    async def _locked(self, where: ColumnElement[bool]) -> Invitation | None:
        return await self.session.scalar(
            select(Invitation).where(where).with_for_update().execution_options(populate_existing=True)
        )

    @staticmethod
    def decide(invitation: Invitation, state: str, now: datetime) -> None:
        invitation.state = state
        invitation.decided_at = now

    @staticmethod
    def replace_link(invitation: Invitation, token_hash: str, now: datetime, expires_at: datetime) -> None:
        invitation.token_hash = token_hash
        invitation.link_created_at = now
        invitation.expires_at = expires_at
