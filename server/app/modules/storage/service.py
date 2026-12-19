"""Storage use cases (plan 002, tech design D5): store a file remote-first with the local disk as fallback,
give a local path for reading (restored from the remote when needed), and the status.

Process-wide (one per app). Each blob is recorded in its own short transaction, committed before the caller
commits the version that points at it, so a request never holds a connection while a file uploads.
"""

import asyncio
import hashlib
import logging
import random
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.infra.blob_storage import LocalBlobStorage
from app.modules.storage.domain import LOCAL, REMOTE, SYNC_BASE_SECONDS, SYNC_CAP_SECONDS, backoff, object_key
from app.modules.storage.remote_config import Tuning
from app.modules.storage.remote_guard import Outcome, RemoteGuard
from app.modules.storage.repository import StorageRepository
from app.modules.storage.schemas import LocalStorageOut, RemoteStorageOut, StorageStatusOut
from app.shared.actor import Actor
from app.shared.errors import Forbidden, StorageFailed, StorageUnavailable
from app.shared.ports import Clock, StoredBlob

log = logging.getLogger("devhub.storage")
UNAVAILABLE = "This file is kept in remote storage, which cannot be reached now; nothing is lost."
UNAVAILABLE_FIX = "Try again in a few minutes."
MISSING = "The stored file is missing on the server."
MISSING_FIX = "Tell the admin of this dev-hub (storage); the file has to be pushed again."
DISK_FULL = "The server's disk cannot take the file now."
DISK_FIX = "Retry later; if it fails again, tell the admin (storage)."


class StorageService:
    def __init__(
        self,
        local: LocalBlobStorage,
        guard: RemoteGuard,
        sessions: async_sessionmaker[AsyncSession],
        key_root: str,
        tuning: Tuning,
        clock: Clock,
    ) -> None:
        self.local = local
        self.guard = guard
        self.sessions = sessions
        self.key_root = key_root
        self.tuning = tuning
        self.clock = clock
        self._restoring: dict[tuple[UUID, str], asyncio.Lock] = {}

    def key(self, workspace_id: UUID, sha256: str) -> str:
        return object_key(self.key_root, workspace_id, sha256)

    async def store(self, workspace_id: UUID, source: BinaryIO, max_bytes: int) -> StoredBlob:
        """Stage on the disk while hashing (limits apply here), then the remote; any remote failure keeps the
        staged file as the durable copy. Raises only when the disk itself fails (StorageFailed, TooLarge)."""
        blob = await self.local.put(workspace_id, source, max_bytes)
        store, error, next_at = LOCAL, None, self.clock.now()
        if self.guard.configured:
            key = self.key(workspace_id, blob.sha256)
            if (
                await self._known_remote(workspace_id, blob.sha256)
                and (await self.guard.verify(key, blob.sha256, blob.size)).ok
            ):
                store = REMOTE  # same content already in the bucket, checked again (it may be gone)
            else:
                path = self.local.path(workspace_id, blob.sha256)
                outcome = await self.guard.put(self.key(workspace_id, blob.sha256), path, blob.sha256, blob.size)
                if outcome.ok:
                    store = REMOTE
                else:
                    error = outcome.error_text
                    next_at = self.clock.now() + timedelta(seconds=self.retry_after(1))
        async with self.sessions() as session:
            await StorageRepository(session).record(
                workspace_id, blob.sha256, blob.size, store, None if store == REMOTE else next_at, error
            )
            await session.commit()
        return blob

    async def local_path(self, workspace_id: UUID, sha256: str) -> Path:
        """A local path to read the blob from: the disk copy, or one restored from the remote and checked."""
        if self.local.has(workspace_id, sha256):
            self.local.touch(workspace_id, sha256)
            return self.local.path(workspace_id, sha256)
        lock = self._restoring.setdefault((workspace_id, sha256), asyncio.Lock())
        try:
            async with lock:
                if self.local.has(workspace_id, sha256):  # another reader restored it meanwhile
                    return self.local.path(workspace_id, sha256)
                return await self._restore(workspace_id, sha256)
        finally:
            if not lock.locked():
                self._restoring.pop((workspace_id, sha256), None)

    async def read_head(self, workspace_id: UUID, sha256: str, max_bytes: int) -> bytes:
        path = await self.local_path(workspace_id, sha256)
        return await asyncio.to_thread(_read_head, path, max_bytes)

    async def status(self, actor: Actor) -> StorageStatusOut:
        """Admin only (FR-13). Counts of the admin's workspace."""
        if not actor.is_admin:
            raise Forbidden(
                "Only the admin of this server sees the storage status.", fix="Ask the admin to look at it."
            )
        async with self.sessions() as session:
            counts = await StorageRepository(session).counts(actor.workspace_id)
        free = await asyncio.to_thread(_free_bytes, self.local.root)
        guard = self.guard
        return StorageStatusOut(
            local=LocalStorageOut(
                files=counts.local,
                bytes=counts.local_bytes,
                free_bytes=free,
                cache_bytes=counts.cache_bytes,
                cache_max_bytes=self.tuning.cache_max_bytes,
            ),
            remote=RemoteStorageOut(
                name=guard.name if guard.configured else None,
                kind=guard.store.kind if guard.store is not None else ("s3" if guard.configured else None),
                state=guard.state,
                stored=counts.remote,
                waiting=counts.local if guard.configured else 0,
                failing=counts.failing if guard.configured else 0,
                last_success_at=guard.last_success_at,
                last_error=guard.last_error,
            ),
        )

    async def check_remote(self) -> list[tuple[str, bool, str]]:
        """Connection check for the admin (`python -m app.cli storage check`): list, write, read back and compare
        one small fixed object `<key root>/_probe/check`. Nothing is deleted; the same key is overwritten."""
        if not self.guard.configured:
            return [("configured", False, "DEVHUB_STORAGE_REMOTE is empty: files stay on this disk")]
        steps = [("list (probe)", await self.guard.probe_now())]
        body = f"dev-hub storage check {self.key_root}\n".encode()
        sha = hashlib.sha256(body).hexdigest()
        folder = self.local.root / ".check"
        await asyncio.to_thread(folder.mkdir, parents=True, exist_ok=True)
        source, back = folder / "probe", folder / "probe-back"
        await asyncio.to_thread(source.write_bytes, body)
        key = f"{self.key_root}/_probe/check"
        steps.append(("write + verify size and sha256", await self.guard.put(key, source, sha, len(body))))
        read = await self.guard.fetch(key, back, len(body))
        if read.ok and hashlib.sha256(await asyncio.to_thread(back.read_bytes)).hexdigest() != sha:
            read = Outcome(False, "read_back_mismatch")
        steps.append(("read back + compare", read))
        for leftover in (source, back):
            leftover.unlink(missing_ok=True)
        return [(name, o.ok, "ok" if o.ok else o.error_text) for name, o in steps]

    async def verify_remote(self, deep: bool) -> tuple[int, list[str]]:
        """Read only: every file recorded as kept remotely is in the configured bucket with its size and SHA-256
        metadata (`deep`: downloaded and hashed). Returns (files checked, problems). Used after copying a bucket
        to a new provider (deploy/CLAUDE.md "Switching provider")."""
        checked, after = 0, None
        problems: list[str] = []
        while True:
            async with self.sessions() as session:
                page = await StorageRepository(session).remote_page(after, 200)
            if not page:
                return checked, problems
            for row in page:
                checked += 1
                key = self.key(row.workspace_id, row.sha256)
                outcome = await self.guard.verify(key, row.sha256, row.size, count_mismatch=False)
                if outcome.ok and deep:
                    outcome = await self._download_matches(row.workspace_id, key, row.sha256, row.size)
                if not outcome.ok:
                    problems.append(f"{key}: {outcome.error_text}")
            after = (page[-1].workspace_id, page[-1].sha256)

    async def _download_matches(self, workspace_id: UUID, key: str, sha256: str, size: int) -> Outcome:
        temp = self.local.temp_path(workspace_id)
        try:
            fetched = await self.guard.fetch(key, temp, size)
            if not fetched.ok:
                return fetched
            digest = await asyncio.to_thread(_sha256_of, temp)
            return fetched if digest == sha256 else Outcome(False, "content_mismatch")
        finally:
            temp.unlink(missing_ok=True)

    def retry_after(self, attempt: int) -> float:
        return backoff(attempt, SYNC_BASE_SECONDS, SYNC_CAP_SECONDS, random.random())  # noqa: S311

    def now(self) -> datetime:
        return self.clock.now()

    async def _known_remote(self, workspace_id: UUID, sha256: str) -> bool:
        async with self.sessions() as session:
            row = await StorageRepository(session).get(workspace_id, sha256)
            return row is not None and row.store == REMOTE

    async def _restore(self, workspace_id: UUID, sha256: str) -> Path:
        async with self.sessions() as session:
            row = await StorageRepository(session).get(workspace_id, sha256)
        if row is None or row.store != REMOTE:
            log.error("a stored file is missing from the disk", extra={"fields": {"sha256": sha256}})
            raise StorageFailed(MISSING, fix=MISSING_FIX)
        if not self.guard.usable:
            raise StorageUnavailable(UNAVAILABLE, fix=UNAVAILABLE_FIX)
        try:
            temp = self.local.temp_path(workspace_id)
        except OSError as exc:
            raise StorageFailed(DISK_FULL, fix=DISK_FIX) from exc
        outcome = await self.guard.fetch(self.key(workspace_id, sha256), temp, row.size)
        if not outcome.ok:
            temp.unlink(missing_ok=True)
            if outcome.code == "local_io":
                raise StorageFailed(DISK_FULL, fix=DISK_FIX)
            raise StorageUnavailable(UNAVAILABLE, fix=UNAVAILABLE_FIX)
        try:
            matches = await self.local.put_from_file(workspace_id, sha256, temp)
        except OSError as exc:
            temp.unlink(missing_ok=True)
            raise StorageFailed(DISK_FULL, fix=DISK_FIX) from exc
        if not matches:
            log.error("remote object does not match its sha256; not served", extra={"fields": {"sha256": sha256}})
            raise StorageUnavailable(UNAVAILABLE, fix=UNAVAILABLE_FIX)
        async with self.sessions() as session:
            await StorageRepository(session).set_cached(workspace_id, sha256, True)
            await session.commit()
        return self.local.path(workspace_id, sha256)


def _read_head(path: Path, max_bytes: int) -> bytes:
    with path.open("rb") as handle:
        return handle.read(max_bytes)


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _free_bytes(root: Path) -> int:
    folder = root if root.exists() else root.parent
    try:
        return shutil.disk_usage(folder).free
    except OSError:
        return 0
