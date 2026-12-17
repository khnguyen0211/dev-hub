"""Queries and rows of the users module (ADR 0007): workspaces, users and web sessions.

The repository never authorizes; services call it for an already authenticated actor.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import insert_or_conflict
from app.modules.users.models import User, UserSession, Workspace


class UsersRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def first_workspace(self) -> Workspace | None:
        return await self.session.scalar(select(Workspace).order_by(Workspace.created_at).limit(1))

    async def add_workspace(self) -> Workspace:
        workspace = Workspace(name="default")
        self.session.add(workspace)
        await self.session.flush()
        return workspace

    async def insert_user(
        self, workspace_id: UUID, email: str, display_name: str, password_hash: str, *, is_admin: bool = False
    ) -> User | None:
        """In the caller's transaction: the new user, or None when the e-mail is taken (also by a parallel insert)."""

        async def write() -> User:
            user = User(
                workspace_id=workspace_id,
                email=email,
                display_name=display_name,
                password_hash=password_hash,
                is_admin=is_admin,
            )
            self.session.add(user)
            await self.session.flush()
            return user

        return await insert_or_conflict(self.session, write)

    async def user_by_email(self, email: str) -> User | None:
        return await self.session.scalar(select(User).where(User.email == email))

    async def user(self, user_id: UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def users_by_ids(self, ids: list[UUID]) -> list[User]:
        if not ids:
            return []
        return list((await self.session.scalars(select(User).where(User.id.in_(ids)))).all())

    def add_web_session(self, id_hash: str, user_id: UUID, expires_at: datetime) -> None:
        self.session.add(UserSession(id_hash=id_hash, user_id=user_id, expires_at=expires_at))

    async def delete_web_session(self, id_hash: str) -> bool:
        found = await self.session.get(UserSession, id_hash)
        if found is None:
            return False
        await self.session.delete(found)
        return True

    async def user_of_session(self, id_hash: str, now: datetime) -> User | None:
        row = await self.session.execute(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(UserSession.id_hash == id_hash, UserSession.expires_at > now)
        )
        return row.scalar_one_or_none()
