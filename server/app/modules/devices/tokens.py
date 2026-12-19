"""Device tokens: grants of a client on a device, access and refresh tokens, rotation and reuse (D4.2).

The one way from a token to an actor, for REST and MCP alike. Tokens are read from the database on every call, so
revoking a device or a grant takes effect on the next one.
"""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.devices import domain
from app.modules.devices.models import OAuthGrant, OAuthToken
from app.modules.devices.repository import ACCESS, REFRESH, DevicesRepository, NewToken
from app.modules.devices.schemas import LiveAccess, StoredToken, TokenPair
from app.modules.devices.service import DevicesService
from app.modules.users.service import UsersService
from app.shared.actor import UserActor
from app.shared.errors import Conflict, Unauthenticated

if TYPE_CHECKING:
    from app.services import AppContext

REFUSED = "This sign-in has ended (expired, revoked or replaced)."
REFUSED_FIX = "Connect the device again: `devhub login <address>` or `claude mcp login dev-hub`."


class TokensService:
    def __init__(self, session: AsyncSession, ctx: "AppContext", devices: DevicesService, users: UsersService) -> None:
        self.session = session
        self.ctx = ctx
        self.devices = devices
        self.users = users
        self.repo = DevicesRepository(session)

    async def grant_for(self, device_id: UUID, client_id: str, client_name: str) -> UUID:
        """In the caller's transaction: the live grant of this client on this device, made when there is none."""
        grant = (
            await self.repo.live_grant(device_id, client_id)
            or await self.repo.insert_grant(device_id, client_id, client_name)
            or await self.repo.live_grant(device_id, client_id)
        )
        if grant is None:  # the winner of the race was revoked in between
            raise Conflict("The device was revoked while it was being connected.", fix="Connect the device again.")
        return grant.id

    async def client_of_grant(self, grant_id: UUID) -> str | None:
        """The OAuth client of a live grant; None when the grant or its device was revoked."""
        return await self.repo.client_of_live_grant(grant_id)

    async def issue(self, grant_id: UUID, scopes: list[str], resource: str) -> TokenPair:
        """In the caller's transaction: a new access token and a new refresh token of the grant."""
        now = self.ctx.clock.now()
        access, refresh = domain.new_access_token(), domain.new_refresh_token()
        for secret, kind, lifetime in ((access, ACCESS, domain.ACCESS_TTL), (refresh, REFRESH, domain.REFRESH_TTL)):
            self.repo.add_token(
                NewToken(secret.hash, secret.prefix, grant_id, kind, scopes, resource, now, now + lifetime)
            )
        return TokenPair(access.plain, refresh.plain, int(domain.ACCESS_TTL.total_seconds()), scopes)

    async def revoke_grant(self, grant_id: UUID) -> None:
        """In the caller's transaction: ends the grant and every token of it (a replayed code)."""
        await self.repo.revoke_grant(grant_id, self.ctx.clock.now())

    # ---- access tokens --------------------------------------------------------------------------
    async def load_access(self, plain: str) -> LiveAccess | None:
        """The live access token and its user, or None. Issued for another resource counts as unknown."""
        token_hash = domain.access_token_hash(plain)
        now = self.ctx.clock.now()
        found = await self.repo.live_token(token_hash, ACCESS, now) if token_hash else None
        if found is None:
            return None
        token, grant, device = found
        user = await self.users.user(device.user_id)
        if user is None or token.resource != self.ctx.settings.mcp_resource:
            return None
        if device.last_used_at is None or now - device.last_used_at >= domain.TOUCH_EVERY:
            await self.devices.touch(device.id, grant.id)
        return LiveAccess(_stored(token, grant), user.acting(device.id, device.name))

    async def actor_from_access_token(self, plain: str) -> UserActor | None:
        live = await self.load_access(plain)
        return live.actor if live else None

    # ---- refresh tokens -------------------------------------------------------------------------
    async def load_refresh(self, plain: str) -> StoredToken | None:
        """A refresh token of a live grant, also when it was used already, so `rotate_refresh` sees the reuse."""
        token_hash = domain.refresh_token_hash(plain)
        found = await self.repo.live_token(token_hash, REFRESH, self.ctx.clock.now()) if token_hash else None
        return _stored(found[0], found[1]) if found else None

    async def rotate_refresh(self, plain: str, scopes: list[str]) -> TokenPair:
        """A new pair for a refresh token; its reuse ends the grant, but for one reuse within the grace window
        (two windows of one client refreshing together; owner, requirements §9.8)."""
        token_hash = domain.refresh_token_hash(plain)
        token = await self.repo.lock_token(token_hash) if token_hash else None
        now = self.ctx.clock.now()
        if token is None or token.kind != REFRESH or token.revoked_at is not None or token.expires_at <= now:
            raise Unauthenticated(REFUSED, fix=REFUSED_FIX)
        if await self.repo.client_of_live_grant(token.grant_id) is None:
            raise Unauthenticated(REFUSED, fix=REFUSED_FIX)
        use = domain.refresh_use(token.used_at, token.grace_used_at, now)
        if use == "reused":
            await self.repo.revoke_grant(token.grant_id, now)
            await self.session.commit()  # the revocation must outlive the refusal
            raise Unauthenticated(REFUSED, fix=REFUSED_FIX)
        if use == "first":
            self.repo.mark_used(token, now)
        else:
            self.repo.mark_grace_used(token, now)
        pair = await self.issue(token.grant_id, scopes, token.resource)
        await self.session.commit()
        return pair

    async def revoke_grant_of_token(self, grant_id: UUID) -> None:
        """Sign-out of one client (`devhub logout`, RFC 7009): its grant and every token of it."""
        await self.repo.revoke_grant(grant_id, self.ctx.clock.now())
        await self.session.commit()

    # ---- background -----------------------------------------------------------------------------
    async def clients_in_use(self) -> list[str]:
        """OAuth clients with a live refresh token: the oauth module keeps them."""
        return await self.repo.clients_with_live_tokens(self.ctx.clock.now())

    async def cleanup(self) -> int:
        """Deletes tokens expired or revoked for a week; returns how many."""
        deleted = await self.repo.delete_dead_tokens(self.ctx.clock.now() - domain.DEAD_TOKEN_KEPT)
        await self.session.commit()
        return deleted


def _stored(token: OAuthToken, grant: OAuthGrant) -> StoredToken:
    return StoredToken(token.grant_id, grant.client_id, list(token.scopes), token.resource, token.expires_at)
