"""Queries and rows of the storage module (ADR 0007). Each method runs in the session it is given."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import case, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.storage.domain import LOCAL, REMOTE
from app.modules.storage.models import Blob


@dataclass(frozen=True, slots=True)
class BlobCounts:
    remote: int
    local: int
    failing: int  # local files whose last try to reach the remote failed
    cache_files: int
    cache_bytes: int
    local_bytes: int  # files kept only on this disk


class StorageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record(
        self,
        workspace_id: UUID,
        sha256: str,
        size: int,
        store: str,
        next_sync_at: datetime | None,
        last_error: str | None,
    ) -> None:
        """Insert the blob, or update a known one: a local copy exists now, and a verified remote upload
        upgrades a row still waiting for the remote. A row already on the remote stays there."""
        new = insert(Blob).values(
            workspace_id=workspace_id,
            sha256=sha256,
            size=size,
            store=store,
            cached=True,
            sync_attempts=0,
            next_sync_at=next_sync_at,
            last_error=last_error,
        )
        upgrade = (new.excluded.store == REMOTE) & (Blob.store == LOCAL)
        await self.session.execute(
            new.on_conflict_do_update(
                index_elements=[Blob.workspace_id, Blob.sha256],
                set_={
                    "cached": True,
                    "store": case((upgrade, REMOTE), else_=Blob.store),
                    "sync_attempts": case((upgrade, 0), else_=Blob.sync_attempts),
                    "next_sync_at": case((upgrade, None), else_=Blob.next_sync_at),
                    "last_error": case((upgrade, None), else_=Blob.last_error),
                },
            )
        )

    async def get(self, workspace_id: UUID, sha256: str) -> Blob | None:
        return await self.session.get(Blob, (workspace_id, sha256))

    async def claim_due(self, now: datetime, lease_until: datetime, limit: int) -> list[Blob]:
        """Local blobs due for the remote, oldest first; leased so a second worker skips them."""
        rows = list(
            await self.session.scalars(
                select(Blob)
                .where(Blob.store == LOCAL, Blob.next_sync_at <= now)
                .order_by(Blob.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        if rows:
            await self.session.execute(
                update(Blob)
                .where(tuple_(Blob.workspace_id, Blob.sha256).in_([(r.workspace_id, r.sha256) for r in rows]))
                .values(next_sync_at=lease_until)
            )
        return rows

    async def mark_remote(self, workspace_id: UUID, sha256: str) -> None:
        await self._set(workspace_id, sha256, store=REMOTE, sync_attempts=0, next_sync_at=None, last_error=None)

    async def mark_sync_failed(
        self, workspace_id: UUID, sha256: str, attempts: int, next_sync_at: datetime, error: str
    ) -> None:
        await self._set(workspace_id, sha256, sync_attempts=attempts, next_sync_at=next_sync_at, last_error=error[:200])

    async def set_cached(self, workspace_id: UUID, sha256: str, cached: bool) -> None:
        await self._set(workspace_id, sha256, cached=cached)

    async def cached_remote(self) -> list[tuple[UUID, str, int]]:
        rows = await self.session.execute(
            select(Blob.workspace_id, Blob.sha256, Blob.size).where(Blob.store == REMOTE, Blob.cached.is_(True))
        )
        return [(r[0], r[1], r[2]) for r in rows]

    async def remote_page(self, after: tuple[UUID, str] | None, limit: int) -> list[Blob]:
        query = select(Blob).where(Blob.store == REMOTE).order_by(Blob.workspace_id, Blob.sha256).limit(limit)
        if after is not None:
            query = query.where(tuple_(Blob.workspace_id, Blob.sha256) > after)
        return list(await self.session.scalars(query))

    async def counts(self, workspace_id: UUID) -> BlobCounts:
        row = (
            await self.session.execute(
                select(
                    func.count().filter(Blob.store == REMOTE),
                    func.count().filter(Blob.store == LOCAL),
                    func.count().filter(Blob.store == LOCAL, Blob.sync_attempts > 0),
                    func.count().filter(Blob.store == REMOTE, Blob.cached.is_(True)),
                    func.coalesce(func.sum(Blob.size).filter(Blob.store == REMOTE, Blob.cached.is_(True)), 0),
                    func.coalesce(func.sum(Blob.size).filter(Blob.store == LOCAL), 0),
                ).where(Blob.workspace_id == workspace_id)
            )
        ).one()
        return BlobCounts(*(int(v) for v in row))

    async def _set(self, workspace_id: UUID, sha256: str, **values: object) -> None:
        await self.session.execute(
            update(Blob).where(Blob.workspace_id == workspace_id, Blob.sha256 == sha256).values(**values)
        )
