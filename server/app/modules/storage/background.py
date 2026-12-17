"""Background storage jobs (plan 002, tech design D5), asyncio tasks in the server process:

- sync: files kept on the disk by the fallback go to the remote once it works, oldest first, verified;
- probe: while the remote is down, one cheap call with backoff until it answers;
- cache: local copies of remote files above the budget are dropped, least recently read first.

Each job runs under a supervisor: an exception is logged and the job starts again 30 s later, so storage never
stops the server. Jobs share nothing but the database rows (leased with SKIP LOCKED) and the RemoteGuard.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from uuid import UUID

from app.modules.storage.domain import REMOTE, CachedCopy, pick_evictions
from app.modules.storage.repository import StorageRepository
from app.modules.storage.service import StorageService

log = logging.getLogger("devhub.storage")
SYNC_BATCH = 10
SYNC_IDLE_SECONDS = 10.0
CACHE_EVERY_SECONDS = 600.0
RESTART_SECONDS = 30.0
LEASE = timedelta(hours=2)  # longer than a batch of large files at the slowest accepted rate


async def sync_once(storage: StorageService) -> int:
    """Pushes one batch of waiting files; returns how many reached the remote."""
    guard = storage.guard
    if guard.store is None or not await guard.probe_if_due():
        return 0
    async with storage.sessions() as session:
        due = await StorageRepository(session).claim_due(storage.now(), storage.now() + LEASE, SYNC_BATCH)
        await session.commit()
    done = 0
    for blob in due:
        ws, sha = blob.workspace_id, blob.sha256
        if not storage.local.has(ws, sha):
            log.error("a file waiting for the remote is missing from the disk", extra={"fields": {"sha256": sha}})
            await _failed(storage, blob.workspace_id, sha, blob.sync_attempts + 1, "local_missing")
            continue
        outcome = await guard.put(storage.key(ws, sha), storage.local.path(ws, sha), sha, blob.size)
        async with storage.sessions() as session:
            repo = StorageRepository(session)
            if outcome.ok:
                await repo.mark_remote(ws, sha)
                done += 1
            elif outcome.code in {"skipped_down", "disabled"}:
                await repo.mark_sync_failed(ws, sha, blob.sync_attempts, storage.now(), blob.last_error or "")
            else:
                attempts = blob.sync_attempts + 1
                await repo.mark_sync_failed(
                    ws,
                    sha,
                    attempts,
                    storage.now() + timedelta(seconds=storage.retry_after(attempts)),
                    outcome.error_text,
                )
            await session.commit()
    return done


async def cache_once(storage: StorageService) -> int:
    """Drops least recently read local copies of remote files above the budget; returns how many.

    Only while the remote can serve them back: with no remote or a wrong one, every copy stays."""
    if not storage.guard.usable:
        return 0
    async with storage.sessions() as session:
        rows = await StorageRepository(session).cached_remote()
    copies, gone = [], []
    for ws, sha, size in rows:
        last_read = storage.local.last_read(ws, sha)
        if last_read is None:
            gone.append((ws, sha))
        else:
            copies.append(CachedCopy(ws, sha, size, last_read))
    chosen = pick_evictions(copies, sum(c.size for c in copies), storage.tuning.cache_max_bytes)
    async with storage.sessions() as session:
        repo = StorageRepository(session)
        for ws, sha in gone + [(c.workspace_id, c.sha256) for c in chosen]:
            await repo.set_cached(ws, sha, False)  # committed before the file goes: a crash leaves a spare file
        await session.commit()
    for copy in chosen:
        async with storage.sessions() as session:
            row = await StorageRepository(session).get(copy.workspace_id, copy.sha256)
        read_since = storage.local.last_read(copy.workspace_id, copy.sha256) != copy.last_read
        if row is None or row.store != REMOTE or read_since:  # read meanwhile: keep it, it is cached again
            async with storage.sessions() as session:
                await StorageRepository(session).set_cached(copy.workspace_id, copy.sha256, True)
                await session.commit()
            continue
        storage.local.remove(copy.workspace_id, copy.sha256)
    return len(chosen)


async def _failed(storage: StorageService, ws: UUID, sha: str, attempts: int, error: str) -> None:
    async with storage.sessions() as session:
        await StorageRepository(session).mark_sync_failed(
            ws, sha, attempts, storage.now() + timedelta(seconds=storage.retry_after(attempts)), error
        )
        await session.commit()


async def supervise(name: str, step: Callable[[], Awaitable[int]], idle_seconds: float) -> None:
    """Runs `step` forever: again at once while it does work, after `idle_seconds` when idle, after 30 s on error."""
    while True:
        try:
            worked = await step()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("storage job failed; restarting", extra={"fields": {"job": name}})
            await asyncio.sleep(RESTART_SECONDS)
            continue
        await asyncio.sleep(0 if worked else idle_seconds)


def start_jobs(storage: StorageService) -> list[asyncio.Task[None]]:
    removed = storage.local.sweep_temp_files()
    if removed:
        log.info("removed unfinished upload files", extra={"fields": {"count": removed}})
    jobs = [asyncio.create_task(supervise("cache", lambda: cache_once(storage), CACHE_EVERY_SECONDS))]
    if storage.guard.store is not None:
        jobs.append(asyncio.create_task(supervise("sync", lambda: sync_once(storage), SYNC_IDLE_SECONDS)))
    return jobs


async def stop_jobs(jobs: list[asyncio.Task[None]]) -> None:
    for job in jobs:
        job.cancel()
    await asyncio.gather(*jobs, return_exceptions=True)
