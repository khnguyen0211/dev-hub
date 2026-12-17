"""The MCP SDK's OAuth provider protocol on top of our services (plan 003 D2.2, D4.2): a thin adapter, no rule here.

The SDK owns the HTTP side (metadata, parsing, PKCE, redirect checks); `OAuthService` and `TokensService` own the
rules and the data. Each method opens its own database session and maps our errors to the SDK's.
"""

import logging
from typing import Any
from uuid import UUID

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    RefreshToken,
    RegistrationError,
    TokenError,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl

from app.infra.database_down import describe, is_database_down
from app.infra.request_context import client_address
from app.modules.devices.schemas import TokenPair
from app.modules.oauth.schemas import AuthorizationIn, ClientRegistrationIn
from app.services import AppContext, open_services
from app.shared.actor import UserActor
from app.shared.errors import AppError, RateLimited

log = logging.getLogger("devhub.oauth")


class DeviceAccessToken(AccessToken):
    grant_id: UUID


class DeviceRefreshToken(RefreshToken):
    grant_id: UUID


def claims_of(actor: UserActor) -> dict[str, Any]:
    return {
        "user_id": str(actor.user_id),
        "workspace_id": str(actor.workspace_id),
        "name": actor.name,
        "email": actor.email,
        "is_admin": actor.is_admin,
        "device_id": str(actor.device_id),
        "device_name": actor.device_name,
    }


def actor_from_claims(claims: dict[str, Any]) -> UserActor:
    return UserActor(
        UUID(claims["user_id"]),
        UUID(claims["workspace_id"]),
        claims["name"],
        claims["email"],
        claims["is_admin"],
        UUID(claims["device_id"]),
        claims["device_name"],
    )


class DevHubOAuthProvider:
    """Implements `OAuthAuthorizationServerProvider[AuthorizationCode, DeviceRefreshToken, DeviceAccessToken]`."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx

    # ---- clients --------------------------------------------------------------------------------
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        async with open_services(self.ctx) as services:
            stored = await services.oauth.get_client(client_id)
        return OAuthClientInformationFull.model_validate(stored) if stored else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        """Changes `client_info` in place: the SDK answers the registration with this same object."""
        data = ClientRegistrationIn(
            client_id=client_info.client_id,
            client_name=client_info.client_name,
            redirect_uris=[str(uri) for uri in client_info.redirect_uris or []],
            grant_types=client_info.grant_types,
            metadata=client_info.model_dump(mode="json"),
        )
        try:
            async with open_services(self.ctx) as services:
                changed = await services.oauth.register_client(data, client_address())
        except AppError as exc:
            bad_uri = exc.details.get("reason") == "invalid_redirect_uri"
            raise RegistrationError(
                "invalid_redirect_uri" if bad_uri else "invalid_client_metadata", exc.message
            ) from exc
        for key, value in changed.items():
            setattr(client_info, key, value)

    # ---- authorization --------------------------------------------------------------------------
    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        data = AuthorizationIn(
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            redirect_uri_explicit=params.redirect_uri_provided_explicitly,
            code_challenge=params.code_challenge,
            state=params.state,
            scopes=params.scopes,
            resource=params.resource,
        )
        try:
            async with open_services(self.ctx) as services:
                return await services.oauth.start_authorization(data, client_address())
        except RateLimited as exc:
            raise AuthorizeError("temporarily_unavailable", exc.message) from exc
        except AppError as exc:
            target = exc.details.get("reason") == "invalid_target"
            raise AuthorizeError("invalid_target" if target else "invalid_request", exc.message) from exc
        except Exception as exc:  # the database is down: the client may try again (D7); a bug stays an error
            if not is_database_down(exc):
                raise
            log.error("an authorization request could not be kept", extra={"fields": describe(exc)})
            raise AuthorizeError("temporarily_unavailable", "Try again in a moment.") from exc

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        async with open_services(self.ctx) as services:
            code = await services.oauth.load_code(authorization_code)
        if code is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=code.scopes,
            expires_at=code.expires_at.timestamp(),
            client_id=code.client_id,
            code_challenge=code.code_challenge,
            redirect_uri=AnyUrl(code.redirect_uri),
            redirect_uri_provided_explicitly=code.redirect_uri_explicit,
            resource=code.resource,
        )

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        try:
            async with open_services(self.ctx) as services:
                return _tokens(await services.oauth.exchange_code(authorization_code.code))
        except AppError as exc:
            raise TokenError("invalid_grant", exc.message) from exc

    # ---- tokens ---------------------------------------------------------------------------------
    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> DeviceRefreshToken | None:
        async with open_services(self.ctx) as services:
            found = await services.tokens.load_refresh(refresh_token)
        if found is None:
            return None
        return DeviceRefreshToken(
            token=refresh_token,
            client_id=found.client_id,
            scopes=found.scopes,
            expires_at=int(found.expires_at.timestamp()),
            resource=found.resource,
            grant_id=found.grant_id,
        )

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: DeviceRefreshToken, scopes: list[str]
    ) -> OAuthToken:
        try:
            async with open_services(self.ctx) as services:
                return _tokens(await services.tokens.rotate_refresh(refresh_token.token, scopes))
        except AppError as exc:
            raise TokenError("invalid_grant", exc.message) from exc

    async def load_access_token(self, token: str) -> DeviceAccessToken | None:
        async with open_services(self.ctx) as services:
            live = await services.tokens.load_access(token)
        if live is None:
            return None
        return DeviceAccessToken(
            token="",  # the secret goes no further than this check
            client_id=live.token.client_id,
            scopes=live.token.scopes,
            expires_at=int(live.token.expires_at.timestamp()),
            resource=live.token.resource,
            subject=str(live.actor.user_id),
            claims=claims_of(live.actor),
            grant_id=live.token.grant_id,
        )

    async def revoke_token(self, token: DeviceAccessToken | DeviceRefreshToken) -> None:
        async with open_services(self.ctx) as services:
            await services.tokens.revoke_grant_of_token(token.grant_id)

    async def exchange_identity_assertion(self, client: OAuthClientInformationFull, params: object) -> OAuthToken:
        raise TokenError("unsupported_grant_type", "This server offers the authorization code grant only.")


def _tokens(pair: TokenPair) -> OAuthToken:
    return OAuthToken(
        access_token=pair.access,
        expires_in=pair.expires_in,
        scope=" ".join(pair.scopes),
        refresh_token=pair.refresh,
    )
