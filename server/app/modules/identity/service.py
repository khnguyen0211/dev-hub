"""Identity use cases: owner account, web sessions, machines and their tokens (ADR 0006)."""

import asyncio
from datetime import timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.identity import domain
from app.modules.identity.models import Machine, MachineToken, User, UserSession, Workspace
from app.modules.identity.schemas import MachineOut, MachineWithToken
from app.modules.projects.domain import validate_machine_name
from app.shared.actor import Actor, MachineActor, OwnerUser
from app.shared.errors import Conflict, Forbidden, InvalidInput, NotFound, RateLimited, Unauthenticated

if TYPE_CHECKING:
    from app.services import AppContext

TOUCH_EVERY = timedelta(minutes=1)


def require_owner_user(actor: Actor) -> OwnerUser:
    if not isinstance(actor, OwnerUser):
        raise Forbidden("Only the owner, signed in to the web, manages machines.")
    return actor


class IdentityService:
    def __init__(self, session: AsyncSession, ctx: "AppContext", activity: ActivityService) -> None:
        self.session = session
        self.ctx = ctx
        self.activity = activity

    # ---- owner account and sessions -------------------------------------------------------------
    async def create_owner(self, email: str, password: str, display_name: str) -> OwnerUser:
        domain.validate_password(password)
        email = email.strip().lower()
        if "@" not in email:
            raise InvalidInput("Give an email address such as owner@example.com.")
        if await self.session.scalar(select(User.id).limit(1)) is not None:
            raise Conflict("An owner exists already; the MVP has one owner per server.")
        workspace = Workspace(name="default")
        self.session.add(workspace)
        await self.session.flush()
        user = User(
            workspace_id=workspace.id,
            email=email,
            display_name=display_name or email.split("@")[0],
            password_hash=domain.hash_password(password),
        )
        self.session.add(user)
        await self.session.commit()
        return OwnerUser(user.id, workspace.id, user.display_name)

    async def login(self, email: str, password: str, address: str) -> tuple[str, OwnerUser]:
        limiter = self.ctx.login_limiter
        if limiter.blocked(address):
            raise RateLimited("Too many failed sign-ins; wait five minutes and try again.")
        user = await self.session.scalar(select(User).where(User.email == email.strip().lower()))
        # scrypt takes ~32 MB and tens of ms: run it off the event loop, and also for an unknown email (against a
        # dummy hash) so the answer time does not reveal whether the email exists.
        stored = user.password_hash if user is not None else domain.DUMMY_PASSWORD_HASH
        valid = await asyncio.to_thread(domain.verify_password, password, stored)
        if user is None or not valid:
            limiter.failed(address)
            raise Unauthenticated("The email or the password is wrong.")
        limiter.succeeded(address)
        plain = domain.new_session_id()
        expires = self.ctx.clock.now() + timedelta(days=self.ctx.settings.session_days)
        self.session.add(UserSession(id_hash=domain.sha256_hex(plain), user_id=user.id, expires_at=expires))
        await self.session.commit()
        return plain, OwnerUser(user.id, user.workspace_id, user.display_name)

    async def logout(self, session_plain: str) -> None:
        found = await self.session.get(UserSession, domain.sha256_hex(session_plain))
        if found:
            await self.session.delete(found)
            await self.session.commit()

    async def actor_from_session(self, session_plain: str) -> OwnerUser | None:
        row = await self.session.execute(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(
                UserSession.id_hash == domain.sha256_hex(session_plain), UserSession.expires_at > self.ctx.clock.now()
            )
        )
        user = row.scalar_one_or_none()
        return OwnerUser(user.id, user.workspace_id, user.display_name) if user else None

    async def owner_email(self, actor: OwnerUser) -> str:
        return (await self.session.get(User, actor.user_id)).email  # type: ignore[union-attr]

    # ---- machines -------------------------------------------------------------------------------
    async def actor_from_token(self, plain: str) -> MachineActor | None:
        token_hash = domain.parse_token(plain)
        if token_hash is None:
            return None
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
        if row is None:
            return None
        token, machine = row
        now = self.ctx.clock.now()
        if token.last_used_at is None or now - token.last_used_at > TOUCH_EVERY:
            await self.session.execute(update(MachineToken).where(MachineToken.id == token.id).values(last_used_at=now))
            await self.session.execute(update(Machine).where(Machine.id == machine.id).values(last_seen_at=now))
            await self.session.commit()
        return MachineActor(machine.id, machine.workspace_id, machine.name, machine.workspace_role)

    async def list_machines(self, actor: Actor) -> list[MachineOut]:
        owner = require_owner_user(actor)
        machines = (
            await self.session.scalars(
                select(Machine).where(Machine.workspace_id == owner.workspace_id).order_by(Machine.name)
            )
        ).all()
        return [await self._machine_out(m) for m in machines]

    async def create_machine(self, actor: Actor, name: str, workspace_role: str) -> MachineWithToken:
        owner = require_owner_user(actor)
        validate_machine_name(name)
        exists = await self.session.scalar(
            select(Machine.id).where(Machine.workspace_id == owner.workspace_id, Machine.name == name)
        )
        if exists:
            raise Conflict(f"A machine named {name} exists already; pick another name or rotate its token.")
        machine = Machine(workspace_id=owner.workspace_id, name=name, workspace_role=workspace_role)
        self.session.add(machine)
        await self.session.flush()
        token = self._new_token(machine.id)
        self.activity.record(owner, None, "create_machine", "machine", f"machine {name} ({workspace_role})")
        await self.session.commit()
        return MachineWithToken(machine=await self._machine_out(machine), token=token)

    async def rotate_token(self, actor: Actor, machine_id: UUID) -> MachineWithToken:
        owner = require_owner_user(actor)
        machine = await self._owned_machine(owner, machine_id)
        if machine.revoked_at is not None:
            raise Conflict("This machine is revoked; create a new machine instead.")
        await self._revoke_tokens(machine.id)
        token = self._new_token(machine.id)
        self.activity.record(owner, None, "rotate_token", "machine", f"new token for {machine.name}")
        await self.session.commit()
        return MachineWithToken(machine=await self._machine_out(machine), token=token)

    async def revoke_machine(self, actor: Actor, machine_id: UUID) -> MachineOut:
        owner = require_owner_user(actor)
        machine = await self._owned_machine(owner, machine_id)
        machine.revoked_at = self.ctx.clock.now()
        await self._revoke_tokens(machine.id)
        self.activity.record(owner, None, "revoke_machine", "machine", f"revoked {machine.name}")
        await self.session.commit()
        return await self._machine_out(machine)

    async def machine_in_workspace(self, workspace_id: UUID, machine_id: UUID) -> Machine:
        machine = await self.session.get(Machine, machine_id)
        if machine is None or machine.workspace_id != workspace_id:
            raise NotFound("No such machine in this workspace.")
        return machine

    async def machines_by_ids(self, workspace_id: UUID, ids: list[UUID]) -> dict[UUID, Machine]:
        if not ids:
            return {}
        rows = await self.session.scalars(
            select(Machine).where(Machine.workspace_id == workspace_id, Machine.id.in_(ids))
        )
        return {m.id: m for m in rows}

    # ---- helpers --------------------------------------------------------------------------------
    def _new_token(self, machine_id: UUID) -> str:
        token = domain.new_machine_token()
        self.session.add(MachineToken(machine_id=machine_id, prefix=token.prefix, token_hash=token.hash))
        return token.plain

    async def _revoke_tokens(self, machine_id: UUID) -> None:
        await self.session.execute(
            update(MachineToken)
            .where(MachineToken.machine_id == machine_id, MachineToken.revoked_at.is_(None))
            .values(revoked_at=self.ctx.clock.now())
        )

    async def _owned_machine(self, owner: OwnerUser, machine_id: UUID) -> Machine:
        return await self.machine_in_workspace(owner.workspace_id, machine_id)

    async def _machine_out(self, machine: Machine) -> MachineOut:
        prefix = await self.session.scalar(
            select(MachineToken.prefix)
            .where(MachineToken.machine_id == machine.id, MachineToken.revoked_at.is_(None))
            .limit(1)
        )
        return MachineOut(
            id=machine.id,
            name=machine.name,
            workspace_role=machine.workspace_role,
            created_at=machine.created_at,
            last_seen_at=machine.last_seen_at,
            revoked=machine.revoked_at is not None,
            token_prefix=f"dh_{prefix}" if prefix else None,
        )
