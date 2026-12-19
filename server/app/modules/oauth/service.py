"""dev-hub as the OAuth 2.1 authorization server of its MCP endpoint (D4.2): clients, connect requests, codes.

The HTTP side is the MCP SDK's handlers through `mcp/oauth_provider.py`; the decision of the user is `connect.py`;
tokens belong to the devices module.
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.devices.schemas import TokenPair
from app.modules.devices.tokens import TokensService
from app.modules.oauth import domain
from app.modules.oauth.repository import NewRequest, OAuthRepository
from app.modules.oauth.schemas import AuthorizationIn, ClientRegistrationIn, StoredCode
from app.shared.errors import InvalidInput, RateLimited, Unauthenticated

if TYPE_CHECKING:
    from app.services import AppContext

# Kept from a registration; the rest (logos, contacts, key sets) is free text of unbounded size nobody reads.
STORED_METADATA = {
    "client_id",
    "client_id_issued_at",
    "redirect_uris",
    "grant_types",
    "response_types",
    "scope",
    "application_type",
}
CODE_REFUSED = "The authorization code is unknown, expired or used."
CODE_REFUSED_FIX = "Start the sign-in again from the program."


class OAuthService:
    def __init__(self, session: AsyncSession, ctx: "AppContext", tokens: TokensService) -> None:
        self.session = session
        self.ctx = ctx
        self.tokens = tokens
        self.repo = OAuthRepository(session)

    async def register_client(self, data: ClientRegistrationIn, address: str) -> dict[str, Any]:
        """Stores the client and returns the metadata the server changed: every client is public (D10.13)."""
        if not self.ctx.rate_limits.register.hit(address):
            raise RateLimited("Too many client registrations from this address.", fix="Try again in an hour.")
        registration = domain.validate_registration(data.redirect_uris, data.grant_types, data.client_name)
        changed: dict[str, Any] = {
            "client_name": registration.client_name,
            "token_endpoint_auth_method": "none",
            "client_secret": None,
            "client_secret_expires_at": None,
        }
        stored = {key: value for key, value in data.metadata.items() if key in STORED_METADATA and value is not None}
        stored |= {key: value for key, value in changed.items() if value is not None}
        self.repo.add_client(
            data.client_id, registration.client_name, registration.redirect_uris, stored, self.ctx.clock.now()
        )
        await self.session.commit()
        return changed

    async def get_client(self, client_id: str) -> dict[str, Any] | None:
        """The stored registration, as the SDK's client metadata."""
        client = await self.repo.client(client_id) if domain.is_client_id(client_id) else None
        return dict(client.client_metadata) if client else None

    async def start_authorization(self, data: AuthorizationIn, address: str) -> str:
        """Keeps the request for the user's decision; returns the connect page's URL."""
        if not self.ctx.rate_limits.authorize.hit(address):
            raise RateLimited("Too many sign-ins started from this address.", fix="Wait ten minutes, then try again.")
        resource = self.ctx.settings.mcp_resource
        if data.resource is not None and data.resource.rstrip("/") != resource:
            raise InvalidInput(
                f"This server issues tokens for {resource} only.",
                fix=f"Ask for the resource {resource}.",
                details={"reason": "invalid_target"},
            )
        domain.validate_authorization(data.code_challenge, data.state)
        now, request_id = self.ctx.clock.now(), domain.new_request_id()
        self.repo.add_request(
            NewRequest(
                id_hash=request_id.hash,
                client_id=data.client_id,
                redirect_uri=data.redirect_uri,
                redirect_uri_explicit=data.redirect_uri_explicit,
                code_challenge=data.code_challenge,
                state=data.state,
                scopes=domain.scopes_or_default(data.scopes),
                resource=resource,
                created_at=now,
                expires_at=now + domain.REQUEST_TTL,
            )
        )
        await self.session.commit()
        return f"{self.ctx.settings.base_url}/connect?request={request_id.plain}"

    async def load_code(self, plain: str) -> StoredCode | None:
        """The code of a live grant, also when used already, so `exchange_code` sees the replay."""
        code_hash = domain.code_hash(plain)
        code = await self.repo.code(code_hash, self.ctx.clock.now()) if code_hash else None
        client_id = await self.tokens.client_of_grant(code.grant_id) if code else None
        if code is None or client_id is None:
            return None
        return StoredCode(
            client_id=client_id,
            redirect_uri=code.redirect_uri,
            redirect_uri_explicit=code.redirect_uri_explicit,
            code_challenge=code.code_challenge,
            scopes=list(code.scopes),
            resource=code.resource,
            expires_at=code.expires_at,
        )

    async def exchange_code(self, plain: str) -> TokenPair:
        """The first exchange gives tokens; a second one is a replay and ends the grant (RFC 6749 §4.1.2)."""
        code_hash, now = domain.code_hash(plain), self.ctx.clock.now()
        code = await self.repo.code(code_hash, now, lock=True) if code_hash else None
        if code is None or await self.tokens.client_of_grant(code.grant_id) is None:
            raise Unauthenticated(CODE_REFUSED, fix=CODE_REFUSED_FIX)
        if code.used_at is not None:
            await self.tokens.revoke_grant(code.grant_id)
            await self.session.commit()  # the revocation must outlive the refusal
            raise Unauthenticated(CODE_REFUSED, fix=CODE_REFUSED_FIX)
        self.repo.mark_code_used(code, now)
        pair = await self.tokens.issue(code.grant_id, list(code.scopes), code.resource)
        await self.session.commit()
        return pair

    async def cleanup(self) -> int:
        """Deletes expired requests and codes, and clients nobody uses (D7); returns how many rows.

        A client with a live token counts as used now, so `last_used_at` is when its last grant was seen alive."""
        now = self.ctx.clock.now()
        deleted = await self.repo.delete_expired(now)
        await self.repo.mark_clients_used(await self.tokens.clients_in_use(), now)
        deleted += await self.repo.delete_idle_clients(now - domain.UNUSED_CLIENT_TTL, now - domain.IDLE_CLIENT_TTL)
        await self.session.commit()
        return deleted
