"""Identity use cases: owner account, web sessions, machines and their tokens (ADR 0006)."""

import asyncio
from datetime import timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.identity import domain
from app.modules.identity.models import Machine
from app.modules.identity.repository import IdentityRepository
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
        self.repo = IdentityRepository(session)

    # ---- owner account and sessions -------------------------------------------------------------
    async def create_owner(self, email: str, password: str, display_name: str) -> OwnerUser:
        domain.validate_password(password)
        email = email.strip().lower()
        if "@" not in email:
            raise InvalidInput("Give an email address such as owner@example.com.")
        if await self.repo.any_user():
            raise Conflict("An owner exists already; the MVP has one owner per server.")
        user = await self.repo.add_owner(email, display_name or email.split("@")[0], domain.hash_password(password))
        await self.session.commit()
        return OwnerUser(user.id, user.workspace_id, user.display_name)

    async def login(self, email: str, password: str, address: str) -> tuple[str, OwnerUser]:
        limiter = self.ctx.login_limiter
        if limiter.blocked(address):
            raise RateLimited("Too many failed sign-ins; wait five minutes and try again.")
        user = await self.repo.user_by_email(email.strip().lower())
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
        self.repo.add_web_session(domain.sha256_hex(plain), user.id, expires)
        await self.session.commit()
        return plain, OwnerUser(user.id, user.workspace_id, user.display_name)

    async def logout(self, session_plain: str) -> None:
        if await self.repo.delete_web_session(domain.sha256_hex(session_plain)):
            await self.session.commit()

    async def actor_from_session(self, session_plain: str) -> OwnerUser | None:
        user = await self.repo.user_of_session(domain.sha256_hex(session_plain), self.ctx.clock.now())
        return OwnerUser(user.id, user.workspace_id, user.display_name) if user else None

    async def owner_email(self, actor: OwnerUser) -> str:
        return (await self.repo.user(actor.user_id)).email  # type: ignore[union-attr]

    # ---- machines -------------------------------------------------------------------------------
    async def actor_from_token(self, plain: str) -> MachineActor | None:
        token_hash = domain.parse_token(plain)
        if token_hash is None:
            return None
        row = await self.repo.live_token(token_hash)
        if row is None:
            return None
        token, machine = row
        now = self.ctx.clock.now()
        if token.last_used_at is None or now - token.last_used_at > TOUCH_EVERY:
            await self.repo.touch(token.id, machine.id, now)
            await self.session.commit()
        return MachineActor(machine.id, machine.workspace_id, machine.name, machine.workspace_role)

    async def list_machines(self, actor: Actor) -> list[MachineOut]:
        owner = require_owner_user(actor)
        return [await self._machine_out(m) for m in await self.repo.machines(owner.workspace_id)]

    async def create_machine(self, actor: Actor, name: str, workspace_role: str) -> MachineWithToken:
        owner = require_owner_user(actor)
        validate_machine_name(name)
        if await self.repo.machine_name_taken(owner.workspace_id, name):
            raise Conflict(f"A machine named {name} exists already; pick another name or rotate its token.")
        machine = await self.repo.add_machine(owner.workspace_id, name, workspace_role)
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
        self.repo.mark_revoked(machine, self.ctx.clock.now())
        await self._revoke_tokens(machine.id)
        self.activity.record(owner, None, "revoke_machine", "machine", f"revoked {machine.name}")
        await self.session.commit()
        return await self._machine_out(machine)

    async def machine_in_workspace(self, workspace_id: UUID, machine_id: UUID) -> Machine:
        machine = await self.repo.machine(machine_id)
        if machine is None or machine.workspace_id != workspace_id:
            raise NotFound("No such machine in this workspace.")
        return machine

    async def machines_by_ids(self, workspace_id: UUID, ids: list[UUID]) -> dict[UUID, Machine]:
        return await self.repo.machines_by_ids(workspace_id, ids)

    # ---- helpers --------------------------------------------------------------------------------
    def _new_token(self, machine_id: UUID) -> str:
        token = domain.new_machine_token()
        self.repo.add_token(machine_id, token.prefix, token.hash)
        return token.plain

    async def _revoke_tokens(self, machine_id: UUID) -> None:
        await self.repo.revoke_tokens(machine_id, self.ctx.clock.now())

    async def _owned_machine(self, owner: OwnerUser, machine_id: UUID) -> Machine:
        return await self.machine_in_workspace(owner.workspace_id, machine_id)

    async def _machine_out(self, machine: Machine) -> MachineOut:
        prefix = await self.repo.live_token_prefix(machine.id)
        return MachineOut(
            id=machine.id,
            name=machine.name,
            workspace_role=machine.workspace_role,
            created_at=machine.created_at,
            last_seen_at=machine.last_seen_at,
            revoked=machine.revoked_at is not None,
            token_prefix=f"dh_{prefix}" if prefix else None,
        )
