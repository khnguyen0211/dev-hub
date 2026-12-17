"""Queries and rows of the devices module (ADR 0007): devices, their grants and tokens.

The repository never authorizes; services call it for the actor's own user, or for a token whose hash matched.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import CursorResult, Select, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import insert_or_conflict
from app.modules.devices.models import Device, OAuthGrant, OAuthToken

ACCESS, REFRESH = "access", "refresh"


@dataclass(frozen=True, slots=True)
class NewToken:
    token_hash: str
    prefix: str
    grant_id: UUID
    kind: str
    scopes: list[str]
    resource: str
    created_at: datetime
    expires_at: datetime


class DevicesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- devices --------------------------------------------------------------------------------
    async def live_device(self, user_id: UUID, name: str) -> Device | None:
        return await self.session.scalar(
            select(Device).where(Device.user_id == user_id, Device.name == name, Device.revoked_at.is_(None))
        )

    async def insert_device(self, user_id: UUID, name: str) -> Device | None:
        """In the caller's transaction: the new device, or None when the user has a live one with this name."""

        async def write() -> Device:
            device = Device(user_id=user_id, name=name)
            self.session.add(device)
            await self.session.flush()
            return device

        return await insert_or_conflict(self.session, write)

    async def live_devices(self, user_id: UUID) -> list[Device]:
        """Most recently used first; one never used counts from when it was connected."""
        query = (
            select(Device)
            .where(Device.user_id == user_id, Device.revoked_at.is_(None))
            .order_by(func.coalesce(Device.last_used_at, Device.created_at).desc(), Device.name)
        )
        return list((await self.session.scalars(query)).all())

    async def devices_by_ids(self, ids: list[UUID]) -> list[Device]:
        if not ids:
            return []
        return list((await self.session.scalars(select(Device).where(Device.id.in_(ids)))).all())

    async def lock_live_device(self, user_id: UUID, device_id: UUID) -> Device | None:
        """In the caller's transaction: the user's live device, its row locked."""
        query = (
            select(Device)
            .where(Device.id == device_id, Device.user_id == user_id, Device.revoked_at.is_(None))
            .with_for_update()
        )
        return await self.session.scalar(query)

    async def revoke_device(self, device: Device, now: datetime) -> None:
        """In the caller's transaction: the device, its grants and every token of them."""
        device.revoked_at = now
        grants = select(OAuthGrant.id).where(OAuthGrant.device_id == device.id)
        await self._revoke_grants(grants, now)

    async def touch(self, device_id: UUID, grant_id: UUID, now: datetime) -> None:
        await self.session.execute(update(Device).where(Device.id == device_id).values(last_used_at=now))
        await self.session.execute(update(OAuthGrant).where(OAuthGrant.id == grant_id).values(last_used_at=now))

    # ---- grants ---------------------------------------------------------------------------------
    async def live_grant(self, device_id: UUID, client_id: str) -> OAuthGrant | None:
        return await self.session.scalar(
            select(OAuthGrant).where(
                OAuthGrant.device_id == device_id, OAuthGrant.client_id == client_id, OAuthGrant.revoked_at.is_(None)
            )
        )

    async def insert_grant(self, device_id: UUID, client_id: str, client_name: str) -> OAuthGrant | None:
        """In the caller's transaction: the new grant, or None when a live one exists for this device and client."""

        async def write() -> OAuthGrant:
            grant = OAuthGrant(device_id=device_id, client_id=client_id, client_name=client_name)
            self.session.add(grant)
            await self.session.flush()
            return grant

        return await insert_or_conflict(self.session, write)

    async def client_of_live_grant(self, grant_id: UUID) -> str | None:
        query = (
            select(OAuthGrant.client_id)
            .join(Device, Device.id == OAuthGrant.device_id)
            .where(OAuthGrant.id == grant_id, OAuthGrant.revoked_at.is_(None), Device.revoked_at.is_(None))
        )
        return await self.session.scalar(query)

    async def revoke_grant(self, grant_id: UUID, now: datetime) -> None:
        """In the caller's transaction: the grant and every token of it."""
        await self._revoke_grants(select(OAuthGrant.id).where(OAuthGrant.id == grant_id), now)

    async def live_grants(self, device_ids: list[UUID], now: datetime) -> list[tuple[UUID, str, datetime | None]]:
        """(device, client name, newest refresh expiry or None) per live grant of the devices."""
        if not device_ids:
            return []
        expiry = func.max(OAuthToken.expires_at).filter(
            OAuthToken.kind == REFRESH,
            OAuthToken.used_at.is_(None),
            OAuthToken.revoked_at.is_(None),
            OAuthToken.expires_at > now,
        )
        query = (
            select(OAuthGrant.device_id, OAuthGrant.client_name, expiry)
            .outerjoin(OAuthToken, OAuthToken.grant_id == OAuthGrant.id)
            .where(OAuthGrant.device_id.in_(device_ids), OAuthGrant.revoked_at.is_(None))
            .group_by(OAuthGrant.id)
            .order_by(OAuthGrant.client_name)
        )
        return [(d, n, e) for d, n, e in (await self.session.execute(query)).all()]

    async def clients_with_live_tokens(self, now: datetime) -> list[str]:
        query = (
            select(OAuthGrant.client_id)
            .join(OAuthToken, OAuthToken.grant_id == OAuthGrant.id)
            .where(
                OAuthGrant.revoked_at.is_(None),
                OAuthToken.kind == REFRESH,
                OAuthToken.revoked_at.is_(None),
                OAuthToken.expires_at > now,
            )
            .distinct()
        )
        return list((await self.session.scalars(query)).all())

    # ---- tokens ---------------------------------------------------------------------------------
    def add_token(self, new: NewToken) -> None:
        self.session.add(
            OAuthToken(
                token_hash=new.token_hash,
                prefix=new.prefix,
                grant_id=new.grant_id,
                kind=new.kind,
                scopes=new.scopes,
                resource=new.resource,
                created_at=new.created_at,
                expires_at=new.expires_at,
            )
        )

    async def live_token(
        self, token_hash: str, kind: str, now: datetime
    ) -> tuple[OAuthToken, OAuthGrant, Device] | None:
        """The token with its grant and device when none is revoked and it has not expired (one query). A refresh
        token already used is returned too: the rotation decides what its reuse means."""
        query = (
            select(OAuthToken, OAuthGrant, Device)
            .join(OAuthGrant, OAuthGrant.id == OAuthToken.grant_id)
            .join(Device, Device.id == OAuthGrant.device_id)
            .where(
                OAuthToken.token_hash == token_hash,
                OAuthToken.kind == kind,
                OAuthToken.expires_at > now,
                OAuthToken.revoked_at.is_(None),
                OAuthGrant.revoked_at.is_(None),
                Device.revoked_at.is_(None),
            )
        )
        row = (await self.session.execute(query)).one_or_none()
        return (row[0], row[1], row[2]) if row else None

    async def lock_token(self, token_hash: str) -> OAuthToken | None:
        """In the caller's transaction: the token row, locked and read again after the wait."""
        query = (
            select(OAuthToken)
            .where(OAuthToken.token_hash == token_hash)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(query)

    @staticmethod
    def mark_used(token: OAuthToken, now: datetime) -> None:
        token.used_at = now

    @staticmethod
    def mark_grace_used(token: OAuthToken, now: datetime) -> None:
        token.grace_used_at = now

    async def delete_dead_tokens(self, before: datetime) -> int:
        result = await self.session.execute(
            delete(OAuthToken).where(or_(OAuthToken.expires_at < before, OAuthToken.revoked_at < before))
        )
        return result.rowcount if isinstance(result, CursorResult) else 0

    async def _revoke_grants(self, grant_ids: Select[UUID], now: datetime) -> None:
        await self.session.execute(
            update(OAuthToken)
            .where(OAuthToken.grant_id.in_(grant_ids), OAuthToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.session.execute(
            update(OAuthGrant)
            .where(OAuthGrant.id.in_(grant_ids), OAuthGrant.revoked_at.is_(None))
            .values(revoked_at=now)
        )
