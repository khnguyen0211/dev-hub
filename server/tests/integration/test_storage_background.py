"""Background storage jobs (plan 002 AC-3, D5): fallback files reach the remote once it is back; the cache."""

import asyncio
import hashlib
import uuid

from sqlalchemy import text

from app.infra.jobs import JobStep, start_jobs, stop_jobs, supervise
from app.modules.storage.background import cache_once, job_steps, sync_once
from app.shared.actor import UserActor
from tests.integration.helpers import publish, standard_project
from tests.integration.storage_support import SwitchableStore, all_keys
from tests.integration.test_storage_remote import MSI, rows

# Due by the clock the job compares with: the database's own now() may be a little ahead of it (Docker).
DUE = text("update blobs set next_sync_at = :now")


async def test_fallback_files_reach_the_remote_when_it_is_back(
    switch_hub, switch: SwitchableStore, s3_endpoint: str
) -> None:
    switch.offline = True
    _, dev, _, _, _ = await standard_project(switch_hub)
    for version in ("1.0.0", "1.0.1", "1.0.2"):
        assert (await publish(dev, version, {"SampleSetup.msi": MSI + version.encode()})).status_code == 201
    storage = switch_hub.app.state.ctx.storage
    assert {r[1] for r in await rows(switch_hub)} == {"local"} and storage.guard.state == "down"
    assert await sync_once(storage) == 0  # still down: nothing is tried
    switch.offline = False
    storage.guard.next_probe_at = 0.0
    async with storage.sessions() as session:  # make the backoff due now
        await session.execute(DUE, {"now": storage.now()})
        await session.commit()
    assert await sync_once(storage) == 3
    assert {r[1] for r in await rows(switch_hub)} == {"remote"} and all(r[3] is None for r in await rows(switch_hub))
    keys = all_keys(s3_endpoint)
    assert all(any(hashlib.sha256(MSI + v.encode()).hexdigest() in k for k in keys) for v in ("1.0.0", "1.0.2"))
    status = (await storage.status(_owner_actor(switch_hub, await _workspace(switch_hub)))).remote
    assert (status.state, status.waiting, status.stored) == ("up", 0, 3)


async def test_a_failed_sync_backs_off_and_records_the_error(switch_hub, switch: SwitchableStore) -> None:
    _, dev, _, _, _ = await standard_project(switch_hub)
    switch.broken = True
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    storage = switch_hub.app.state.ctx.storage
    storage.guard.down = False  # one failure does not mark it down; keep it up for the job
    async with storage.sessions() as session:
        await session.execute(DUE, {"now": storage.now()})
        await session.commit()
    assert await sync_once(storage) == 0
    async with storage.sessions() as session:
        row = (await session.execute(text("select sync_attempts, next_sync_at > now(), last_error from blobs"))).one()
    assert row[0] == 1 and row[1] is True and "RuntimeError" in row[2]


async def test_cache_keeps_fallback_files_and_drops_remote_copies(switch_hub, switch: SwitchableStore) -> None:
    _, dev, _, _, _ = await standard_project(switch_hub)
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201  # remote
    switch.offline = True
    assert (await publish(dev, "1.0.1", {"SampleSetup.msi": MSI + b"x"})).status_code == 201  # local only
    storage = switch_hub.app.state.ctx.storage
    assert await cache_once(storage) == 1  # budget ~100 bytes, only the remote file's copy may go
    ws = await _workspace(switch_hub)
    assert not storage.local.has(ws, hashlib.sha256(MSI).hexdigest())
    assert storage.local.has(ws, hashlib.sha256(MSI + b"x").hexdigest())


async def test_supervisor_restarts_a_failing_job(monkeypatch) -> None:
    import app.infra.jobs as jobs_module

    monkeypatch.setattr(jobs_module, "RESTART_SECONDS", 0.01)
    calls = {"n": 0}

    async def flaky() -> int:
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("job bug")
        return 0

    task = asyncio.create_task(supervise(JobStep("test", flaky, 0.01)))
    await asyncio.sleep(0.2)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    assert calls["n"] >= 3


async def test_jobs_start_and_stop_with_the_app(switch_hub) -> None:
    storage = switch_hub.app.state.ctx.storage
    leftover = storage.local.temp_path(await _workspace_or_new(switch_hub))
    jobs = start_jobs(job_steps(storage))
    assert len(jobs) == 2 and not leftover.exists()  # the start sweeps unfinished temp files
    await stop_jobs(jobs)
    assert all(job.done() for job in jobs)


async def _workspace(hub):  # type: ignore[no-untyped-def]

    async with hub.app.state.ctx.db.sessions() as session:
        return (await session.execute(text("select workspace_id from blobs limit 1"))).scalar_one()


async def _workspace_or_new(hub):  # type: ignore[no-untyped-def]

    return uuid.uuid4()


def _owner_actor(hub, workspace):  # type: ignore[no-untyped-def]

    return UserActor(uuid.uuid4(), workspace, "An Tran", "an@example.com", True)
