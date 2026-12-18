"""Remote-first storage with local fallback through the real API (plan 002 AC-1, AC-2, AC-4, AC-5, AC-7, AC-8)."""

import hashlib
import logging
import time

import pytest
from sqlalchemy import text

from app.config import Settings
from app.modules.storage import domain, remote_guard
from app.modules.storage.background import cache_once
from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project
from tests.integration.storage_support import (
    BUCKET,
    FAKE_KEY_ID,
    FAKE_SECRET,
    SwitchableStore,
    all_keys,
    closed_port,
    hub_for,
    remote_settings,
    sdk,
)

MSI = b"MZ" + bytes(range(256)) * 40
LOG = b"09:00:00 INFO start\n09:00:01 ERROR no ack\n"


async def rows(hub: Hub) -> list[tuple[str, str, bool, str | None]]:
    async with hub.app.state.ctx.db.sessions() as session:
        result = await session.execute(text("select sha256, store, cached, last_error from blobs order by sha256"))
        return [tuple(r) for r in result]  # type: ignore[misc]


async def push_everything(hub: Hub) -> tuple[object, object]:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/flow.md": (b"# flow\n", None)})).status_code == 200
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    assert (await push_run(test, "bench-run", "1.0.0", {"bench.log": LOG})).status_code == 201
    return dev, test


async def test_healthy_remote_holds_every_file_verified(remote_hub: Hub, s3_endpoint: str) -> None:
    _, test = await push_everything(remote_hub)
    stored = await rows(remote_hub)
    assert len(stored) == 3 and {r[1] for r in stored} == {"remote"}
    keys = all_keys(s3_endpoint)
    assert len(keys) == 3 and all(k.startswith("devhub/test/") for k in keys)
    assert hashlib.sha256(MSI).hexdigest() in " ".join(keys)
    head = sdk(s3_endpoint).head_object(
        Bucket=BUCKET, Key=next(k for k in keys if hashlib.sha256(MSI).hexdigest() in k)
    )
    assert head["Metadata"]["sha256"] == hashlib.sha256(MSI).hexdigest()
    assert (await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")).content == MSI  # type: ignore[attr-defined]


async def test_unreachable_remote_never_fails_an_upload(settings: Settings) -> None:
    async for hub in hub_for(remote_settings(settings, closed_port())):
        _, test = await push_everything(hub)
        stored = await rows(hub)
        assert {r[1] for r in stored} == {"local"} and all(r[3] for r in stored)
        assert (await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")).content == MSI  # type: ignore[attr-defined]
        sliced = await test.get(f"{P}/runs/1/files/bench.log/lines")  # type: ignore[attr-defined]
        assert sliced.status_code == 200 and sliced.json()["lines"][1]["text"].endswith("no ack")
        assert hub.app.state.ctx.storage.guard.state == "down"


async def test_a_bug_in_the_adapter_never_fails_an_upload(switch_hub: Hub, switch: SwitchableStore) -> None:
    switch.broken = True
    await push_everything(switch_hub)
    assert {r[1] for r in await rows(switch_hub)} == {"local"}


async def test_a_hanging_remote_falls_back_at_the_deadline(
    switch_hub: Hub, switch: SwitchableStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(domain, "DEADLINE_BASE_SECONDS", 0.2)
    monkeypatch.setattr(remote_guard, "GRACE_SECONDS", 0.1)
    real_put = switch.inner.put_object_file
    switch.inner.put_object_file = lambda *a: (time.sleep(2), real_put(*a))  # type: ignore[method-assign]
    _, dev, _, _, _ = await standard_project(switch_hub)
    started = time.monotonic()  # the upload only: making the project is not what the deadline is about
    assert (await publish(dev, "1.0.0", {"SampleSetup.msi": MSI})).status_code == 201
    assert time.monotonic() - started < 2
    assert {r[1] for r in await rows(switch_hub)} == {"local"}


async def test_evicted_copy_is_restored_checked_or_503_while_down(
    switch_hub: Hub, switch: SwitchableStore, s3_endpoint: str
) -> None:
    _, test = await push_everything(switch_hub)
    storage = switch_hub.app.state.ctx.storage
    assert await cache_once(storage) >= 1  # budget of ~100 bytes: copies of remote files go
    msi_sha = hashlib.sha256(MSI).hexdigest()
    assert not storage.local.path(next(iter(await _workspaces(switch_hub))), msi_sha).exists()
    assert (await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")).content == MSI  # type: ignore[attr-defined]
    await cache_once(storage)
    switch.offline = True
    for _ in range(3):  # three failures mark the remote down
        await storage.guard.probe_if_due() if storage.guard.down else await storage.guard.verify("k", "a" * 64, 1)
    answer = await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")  # type: ignore[attr-defined]
    assert answer.status_code == 503 and answer.json()["error"]["code"] == "storage_unavailable"
    assert {r[1] for r in await rows(switch_hub)} == {"remote"}  # nothing lost, still recorded


async def test_a_corrupted_remote_object_is_never_served(switch_hub: Hub, s3_endpoint: str) -> None:
    _, test = await push_everything(switch_hub)
    storage = switch_hub.app.state.ctx.storage
    msi_sha = hashlib.sha256(MSI).hexdigest()
    key = next(k for k in all_keys(s3_endpoint) if msi_sha in k)
    sdk(s3_endpoint).put_object(
        Bucket=BUCKET, Key=key, Body=b"MZ" + b"\x00" * (len(MSI) - 2), Metadata={"sha256": msi_sha}
    )
    await cache_once(storage)
    answer = await test.get(f"{P}/builds/1.0.0/files/SampleSetup.msi")  # type: ignore[attr-defined]
    assert answer.status_code == 503 and answer.json()["error"]["code"] == "storage_unavailable"
    workspace = next(iter(await _workspaces(switch_hub)))
    assert not storage.local.path(workspace, msi_sha).exists()


async def test_status_is_admin_only(remote_hub: Hub) -> None:
    owner, dev, test, _, _ = await standard_project(remote_hub)
    await push(dev, {"knowledge/flow.md": (b"# flow\n", None)})
    for client in (owner, dev):
        answer = await client.get("/api/v1/storage")
        assert answer.status_code == 200, answer.text
        body = answer.json()
        assert body["remote"] == {
            **body["remote"],
            "name": "test-remote",
            "kind": "s3",
            "state": "up",
            "stored": 1,
            "waiting": 0,
        }
        assert body["local"]["free_bytes"] > 0 and body["local"]["cache_bytes"] > 0
    assert (await test.get("/api/v1/storage")).status_code == 403


async def test_no_remote_status_is_disabled(hub: Hub) -> None:
    owner, dev, _, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (b"# flow\n", None)})
    remote = (await owner.get("/api/v1/storage")).json()["remote"]
    assert (remote["state"], remote["name"], remote["waiting"]) == ("disabled", None, 0)
    assert (await owner.get("/api/v1/storage")).json()["local"]["files"] == 1


class Collect(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record) + repr(getattr(record, "fields", "")))


async def test_no_secret_in_logs_or_answers(settings: Settings) -> None:
    collect = Collect()
    async for hub in hub_for(remote_settings(settings, closed_port())):
        root = logging.getLogger()
        root.addHandler(collect)  # after create_app, which replaces the root handlers
        root.setLevel(logging.DEBUG)
        owner, dev, _, _, _ = await standard_project(hub)
        answers = [await push(dev, {"knowledge/flow.md": (b"# flow\n", None)})]
        answers.append(await owner.get("/api/v1/storage"))
        for answer in answers:
            assert FAKE_SECRET not in answer.text and FAKE_KEY_ID not in answer.text
    logging.getLogger().removeHandler(collect)
    text_of_logs = "\n".join(collect.lines)
    assert "storage.remote_failed" in text_of_logs
    assert FAKE_SECRET not in text_of_logs and FAKE_KEY_ID not in text_of_logs


async def _workspaces(hub: Hub) -> set[object]:
    async with hub.app.state.ctx.db.sessions() as session:
        return {r[0] for r in await session.execute(text("select distinct workspace_id from blobs"))}
