"""User use cases: the admin made at install, sign-in and web sessions, users for other modules (ADR 0011)."""

import asyncio
from datetime import timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.users import domain
from app.modules.users.domain import UserRef
from app.modules.users.models import User
from app.modules.users.repository import UsersRepository
from app.modules.users.schemas import CurrentDevice, MeOut
from app.shared.actor import UserActor
from app.shared.errors import Conflict, RateLimited, Unauthenticated

if TYPE_CHECKING:
    from app.services import AppContext


def _ref(user: User) -> UserRef:
    return UserRef(user.id, user.workspace_id, user.email, user.display_name, user.is_admin)


class UsersService:
    def __init__(self, session: AsyncSession, ctx: "AppContext", activity: ActivityService) -> None:
        self.session = session
        self.ctx = ctx
        self.activity = activity
        self.repo = UsersRepository(session)

    # ---- the admin (server command line) --------------------------------------------------------
    async def create_admin(self, email: str, password: str, display_name: str) -> UserActor:
        """`create-owner`: a user who is admin, in the server's workspace (made when there is none)."""
        domain.validate_password(password)
        email = domain.normalize_email(email)
        name = domain.validate_display_name(display_name or email.split("@")[0])
        workspace = await self.repo.first_workspace() or await self.repo.add_workspace()
        hashed = await asyncio.to_thread(domain.hash_password, password)
        user = await self.repo.insert_user(workspace.id, email, name, hashed, is_admin=True)
        if user is None:
            raise Conflict(
                f"A user with the e-mail {email} exists already.",
                fix="Sign in as that user, or use another e-mail.",
                details={"reason": "has_account"},
            )
        await self.session.commit()
        return _ref(user).acting()

    # ---- sign-in and web sessions ---------------------------------------------------------------
    async def login(self, email: str, password: str, address: str) -> tuple[str, UserActor]:
        limiter = self.ctx.rate_limits.login
        if limiter.blocked(address):
            raise RateLimited("Too many failed sign-ins from this address.", fix="Wait five minutes and try again.")
        user = await self.repo.user_by_email(email.strip().lower())
        # scrypt takes ~32 MB and tens of ms: run it off the event loop, and also for an unknown email (against a
        # dummy hash) so the answer time does not reveal whether the email exists.
        stored = user.password_hash if user is not None else domain.DUMMY_PASSWORD_HASH
        valid = await asyncio.to_thread(domain.verify_password, password, stored)
        if user is None or not valid:
            limiter.failed(address)
            raise Unauthenticated(
                "The e-mail or the password is wrong.", fix="Check both and sign in again (letter case matters)."
            )
        limiter.succeeded(address)
        plain = await self.start_session(user.id)
        await self.session.commit()
        return plain, _ref(user).acting()

    async def logout(self, session_plain: str) -> None:
        if await self.repo.delete_web_session(domain.sha256_hex(session_plain)):
            await self.session.commit()

    async def actor_from_session(self, session_plain: str) -> UserActor | None:
        user = await self.repo.user_of_session(domain.sha256_hex(session_plain), self.ctx.clock.now())
        return _ref(user).acting() if user else None

    async def start_session(self, user_id: UUID) -> str:
        """In the caller's transaction: a new web session of the user; the plain id goes into the cookie."""
        plain = domain.new_session_id()
        expires = self.ctx.clock.now() + timedelta(days=self.ctx.settings.session_days)
        self.repo.add_web_session(domain.sha256_hex(plain), user_id, expires)
        return plain

    def me(self, actor: UserActor) -> MeOut:
        device = CurrentDevice(id=actor.device_id, name=actor.device_name or "") if actor.device_id else None
        return MeOut(user_id=actor.user_id, name=actor.name, email=actor.email, is_admin=actor.is_admin, device=device)

    # ---- users for other modules ----------------------------------------------------------------
    async def create_user(self, workspace_id: UUID, email: str, display_name: str, password: str) -> UserRef:
        """In the caller's transaction: a new user (joining from an invitation link, D5.2).

        A taken e-mail, also by a parallel join, is `conflict` with `details.reason = has_account`."""
        domain.validate_password(password)
        name = domain.validate_display_name(display_name)
        hashed = await asyncio.to_thread(domain.hash_password, password)
        user = await self.repo.insert_user(workspace_id, domain.normalize_email(email), name, hashed)
        if user is None:
            raise Conflict(
                "A user with this e-mail exists already.",
                fix="Sign in as that user to accept the invitation.",
                details={"reason": "has_account"},
            )
        return _ref(user)

    async def user_by_email(self, email: str) -> UserRef | None:
        user = await self.repo.user_by_email(email.strip().lower())
        return _ref(user) if user else None

    async def user(self, user_id: UUID) -> UserRef | None:
        user = await self.repo.user(user_id)
        return _ref(user) if user else None

    async def users_by_ids(self, ids: list[UUID]) -> dict[UUID, UserRef]:
        return {u.id: _ref(u) for u in await self.repo.users_by_ids(ids)}
