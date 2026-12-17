"""Queries and rows of the identity module (ADR 0007): workspace, owner, web sessions, machines, tokens.

Machine queries take the workspace id of an already authenticated owner; the repository never authorizes.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.models import Machine, MachineToken, User, UserSession, Workspace


class IdentityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- owner and web sessions -----------------------------------------------------------------
    async def any_user(self) -> bool:
        return await self.session.scalar(select(User.id).limit(1)) is not None

    async def add_owner(self, email: str, display_name: str, password_hash: str) -> User:
        """A new workspace, then its owner (flushed in between: no relationship orders the inserts)."""
        workspace = Workspace(name="default")
        self.session.add(workspace)
        await self.session.flush()
        user = User(workspace_id=workspace.id, email=email, display_name=display_name, password_hash=password_hash)
        self.session.add(user)
        return user

    async def user_by_email(self, email: str) -> User | None:
        return await self.session.scalar(select(User).where(User.email == email))

    async def user(self, user_id: UUID) -> User | None:
        return await self.session.get(User, user_id)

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

    # ---- machines and tokens --------------------------------------------------------------------
    async def live_token(self, token_hash: str) -> tuple[MachineToken, Machine] | None:
        row = (
            await self.session.execute(
                select(MachineToken, Machine)
                .join(Machine, Machine.id == MachineToken.machine_id)
                .where(
                    MachineToken.token_hash == token_hash,
                    MachineToken.revoked_at.is_(None),
                    Machine.revoked_at.is_(None),
                )
            )
        ).first()
        return (row[0], row[1]) if row is not None else None

    async def touch(self, token_id: UUID, machine_id: UUID, now: datetime) -> None:
        await self.session.execute(update(MachineToken).where(MachineToken.id == token_id).values(last_used_at=now))
        await self.session.execute(update(Machine).where(Machine.id == machine_id).values(last_seen_at=now))

    async def machines(self, workspace_id: UUID) -> list[Machine]:
        query = select(Machine).where(Machine.workspace_id == workspace_id).order_by(Machine.name)
        return list((await self.session.scalars(query)).all())

    async def machine_name_taken(self, workspace_id: UUID, name: str) -> bool:
        query = select(Machine.id).where(Machine.workspace_id == workspace_id, Machine.name == name)
        return await self.session.scalar(query) is not None

    async def add_machine(self, workspace_id: UUID, name: str, workspace_role: str) -> Machine:
        """Inserted at once (flushed), so its token can point at it."""
        machine = Machine(workspace_id=workspace_id, name=name, workspace_role=workspace_role)
        self.session.add(machine)
        await self.session.flush()
        return machine

    async def machine(self, machine_id: UUID) -> Machine | None:
        return await self.session.get(Machine, machine_id)

    async def machines_by_ids(self, workspace_id: UUID, ids: list[UUID]) -> dict[UUID, Machine]:
        if not ids:
            return {}
        rows = await self.session.scalars(
            select(Machine).where(Machine.workspace_id == workspace_id, Machine.id.in_(ids))
        )
        return {m.id: m for m in rows}

    @staticmethod
    def mark_revoked(machine: Machine, now: datetime) -> None:
        machine.revoked_at = now

    def add_token(self, machine_id: UUID, prefix: str, token_hash: str) -> None:
        self.session.add(MachineToken(machine_id=machine_id, prefix=prefix, token_hash=token_hash))

    async def revoke_tokens(self, machine_id: UUID, now: datetime) -> None:
        await self.session.execute(
            update(MachineToken)
            .where(MachineToken.machine_id == machine_id, MachineToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    async def live_token_prefix(self, machine_id: UUID) -> str | None:
        return await self.session.scalar(
            select(MachineToken.prefix)
            .where(MachineToken.machine_id == machine_id, MachineToken.revoked_at.is_(None))
            .limit(1)
        )
