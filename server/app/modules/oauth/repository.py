"""Queries and rows of the oauth module (ADR 0007): registered clients, connect requests, authorization codes."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CursorResult, Delete, and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.oauth.models import OAuthClient, OAuthCode, OAuthRequest


@dataclass(frozen=True, slots=True)
class NewRequest:
    id_hash: str
    client_id: str
    redirect_uri: str
    redirect_uri_explicit: bool
    code_challenge: str
    state: str | None
    scopes: list[str]
    resource: str
    created_at: datetime
    expires_at: datetime


class OAuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- clients --------------------------------------------------------------------------------
    def add_client(
        self, client_id: str, client_name: str, redirect_uris: list[str], metadata: dict[str, Any], now: datetime
    ) -> None:
        self.session.add(
            OAuthClient(
                client_id=client_id,
                client_name=client_name,
                redirect_uris=redirect_uris,
                client_metadata=metadata,
                created_at=now,
            )
        )

    async def client(self, client_id: str) -> OAuthClient | None:
        return await self.session.get(OAuthClient, client_id)

    async def mark_clients_used(self, client_ids: list[str], now: datetime) -> None:
        if client_ids:
            await self.session.execute(
                update(OAuthClient).where(OAuthClient.client_id.in_(client_ids)).values(last_used_at=now)
            )

    async def delete_idle_clients(self, never_used_before: datetime, idle_before: datetime) -> int:
        return await self._delete(
            delete(OAuthClient).where(
                or_(
                    and_(OAuthClient.last_used_at.is_(None), OAuthClient.created_at < never_used_before),
                    OAuthClient.last_used_at < idle_before,
                ),
                # A sign-in going on right now keeps its client (deleting it would cascade to the request).
                OAuthClient.client_id.not_in(select(OAuthRequest.client_id)),
            )
        )

    # ---- connect requests -----------------------------------------------------------------------
    def add_request(self, new: NewRequest) -> None:
        self.session.add(
            OAuthRequest(
                id_hash=new.id_hash,
                client_id=new.client_id,
                redirect_uri=new.redirect_uri,
                redirect_uri_explicit=new.redirect_uri_explicit,
                code_challenge=new.code_challenge,
                state=new.state,
                scopes=new.scopes,
                resource=new.resource,
                created_at=new.created_at,
                expires_at=new.expires_at,
            )
        )

    async def open_request(self, id_hash: str, now: datetime, *, lock: bool = False) -> OAuthRequest | None:
        """The request while it is undecided and not expired; `lock` holds it for the decision."""
        query = select(OAuthRequest).where(
            OAuthRequest.id_hash == id_hash, OAuthRequest.decided_at.is_(None), OAuthRequest.expires_at > now
        )
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(query)

    @staticmethod
    def decide(request: OAuthRequest, now: datetime) -> None:
        request.decided_at = now

    # ---- codes ----------------------------------------------------------------------------------
    def add_code(self, code_hash: str, grant_id: UUID, request: OAuthRequest, expires_at: datetime) -> None:
        self.session.add(
            OAuthCode(
                code_hash=code_hash,
                grant_id=grant_id,
                redirect_uri=request.redirect_uri,
                redirect_uri_explicit=request.redirect_uri_explicit,
                code_challenge=request.code_challenge,
                scopes=list(request.scopes),
                resource=request.resource,
                expires_at=expires_at,
            )
        )

    async def code(self, code_hash: str, now: datetime, *, lock: bool = False) -> OAuthCode | None:
        """The code while it has not expired, also when it was used: its replay must be noticed."""
        query = select(OAuthCode).where(OAuthCode.code_hash == code_hash, OAuthCode.expires_at > now)
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(query)

    @staticmethod
    def mark_code_used(code: OAuthCode, now: datetime) -> None:
        code.used_at = now

    # ---- cleanup --------------------------------------------------------------------------------
    async def delete_expired(self, now: datetime) -> int:
        requests = await self._delete(delete(OAuthRequest).where(OAuthRequest.expires_at < now))
        return requests + await self._delete(delete(OAuthCode).where(OAuthCode.expires_at < now))

    async def _delete(self, statement: Delete) -> int:
        result = await self.session.execute(statement)
        return result.rowcount if isinstance(result, CursorResult) else 0
