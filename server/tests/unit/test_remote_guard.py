"""RemoteGuard (plan 002 D2, D7): every failure kind returns an Outcome, never raises; down after three."""

import asyncio
import time
from pathlib import Path

import pytest

from app.modules.storage import domain, remote_guard
from app.modules.storage.remote_guard import RemoteGuard
from app.shared.ports import ObjectInfo, ObjectStoreError

SHA = "a" * 64


class FakeStore:
    kind = "fake"

    def __init__(
        self, put_error: BaseException | None = None, head: ObjectInfo | None = None, hang: float = 0.0
    ) -> None:
        self.put_error = put_error
        self.head = head if head is not None else ObjectInfo(size=3, sha256=SHA)
        self.hang = hang
        self.puts = 0
        self.probe_ok = True

    def put_object_file(self, key: str, path: Path, sha256: str, size: int, deadline: float) -> None:
        self.puts += 1
        if self.hang:
            time.sleep(self.hang)
        if self.put_error:
            raise self.put_error

    def head_object_info(self, key: str) -> ObjectInfo | None:
        return self.head

    def get_object_file(self, key: str, target: Path, deadline: float) -> None:
        raise ObjectStoreError("NoSuchKey", "gone", retryable=False)

    def probe_bucket(self) -> None:
        if not self.probe_ok:
            raise ObjectStoreError("EndpointConnectionError", "no route", retryable=True)


def guard(store: FakeStore | None, problem: str | None = None) -> RemoteGuard:
    return RemoteGuard(store, "test-remote", problem, 2 * 1024**2)


async def test_success_is_verified_by_size_and_sha(tmp_path: Path) -> None:
    result = await guard(FakeStore()).put("k", tmp_path / "f", SHA, 3)
    assert result.ok


@pytest.mark.parametrize(
    "error",
    [
        ObjectStoreError("AccessDenied", "denied", retryable=False),
        RuntimeError("bug in the adapter"),
        OSError("disk"),
        ValueError("unexpected"),
    ],
)
async def test_any_exception_is_a_failure_not_a_raise(tmp_path: Path, error: BaseException) -> None:
    result = await guard(FakeStore(put_error=error)).put("k", tmp_path / "f", SHA, 3)
    assert not result.ok and result.code


async def test_wrong_head_is_a_verify_mismatch(tmp_path: Path) -> None:
    for head in (ObjectInfo(size=4, sha256=SHA), ObjectInfo(size=3, sha256="b" * 64), ObjectInfo(size=3, sha256=None)):
        result = await guard(FakeStore(head=head)).put("k", tmp_path / "f", SHA, 3)
        assert (result.ok, result.code) == (False, "verify_mismatch")


async def test_a_hanging_remote_hits_the_deadline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(domain, "DEADLINE_BASE_SECONDS", 0.05)
    monkeypatch.setattr(remote_guard, "GRACE_SECONDS", 0.05)
    started = time.monotonic()
    result = await guard(FakeStore(hang=1.0)).put("k", tmp_path / "f", SHA, 3)
    assert (result.ok, result.code) == (False, "deadline")
    assert time.monotonic() - started < 0.9


async def test_three_failures_mark_down_then_calls_are_skipped(tmp_path: Path) -> None:
    store = FakeStore(put_error=ObjectStoreError("SlowDown", "busy", retryable=True))
    g = guard(store)
    for _ in range(3):
        await g.put("k", tmp_path / "f", SHA, 3)
    assert g.state == "down" and store.puts == 3
    result = await g.put("k", tmp_path / "f", SHA, 3)
    assert (result.ok, result.code, store.puts) == (False, "skipped_down", 3)
    assert g.last_error is not None and "SlowDown" in g.last_error


async def test_probe_brings_it_back_up(tmp_path: Path) -> None:
    store = FakeStore(put_error=ObjectStoreError("SlowDown", "busy", retryable=True))
    g = guard(store)
    for _ in range(3):
        await g.put("k", tmp_path / "f", SHA, 3)
    g.next_probe_at = 0.0
    store.probe_ok = False
    assert not await g.probe_if_due()
    assert g.next_probe_at > time.monotonic()  # backoff before the next probe
    g.next_probe_at, store.probe_ok, store.put_error = 0.0, True, None
    assert await g.probe_if_due()
    assert g.state == "up" and g.last_success_at is not None


async def test_disabled_and_misconfigured(tmp_path: Path) -> None:
    off = guard(None)
    assert off.state == "disabled" and not off.configured
    assert (await off.put("k", tmp_path / "f", SHA, 3)).code == "disabled"
    wrong = guard(None, "config: s3_bucket")
    assert (wrong.state, wrong.last_error) == ("down", "config: s3_bucket")
    assert (await wrong.put("k", tmp_path / "f", SHA, 3)).code == "skipped_down"
    assert not await wrong.probe_if_due()


async def test_fetch_failure_is_an_outcome(tmp_path: Path) -> None:
    result = await guard(FakeStore()).fetch("k", tmp_path / "t", 3)
    assert (result.ok, result.code) == (False, "NoSuchKey")


async def test_a_full_pool_falls_back_at_once_without_marking_down(tmp_path: Path) -> None:
    store = FakeStore(hang=0.5)
    g = guard(store)
    first = [asyncio.create_task(g.put("k", tmp_path / "f", SHA, 3)) for _ in range(remote_guard.REMOTE_THREADS)]
    await asyncio.sleep(0.05)
    started = time.monotonic()
    busy = await g.put("k", tmp_path / "f", SHA, 3)
    assert (busy.ok, busy.code) == (False, "busy") and time.monotonic() - started < 0.1
    assert g.state == "up"
    await asyncio.gather(*first)
    assert (await g.put("k", tmp_path / "f", SHA, 3)).ok  # threads are back
    g.shutdown()


async def test_local_disk_errors_never_mark_the_remote_down(tmp_path: Path) -> None:
    g = guard(FakeStore(put_error=ObjectStoreError("local_io", "disk full", retryable=True)))
    for _ in range(5):
        assert (await g.put("k", tmp_path / "f", SHA, 3)).code == "local_io"
    assert g.state == "up"


async def test_persistent_verify_mismatch_marks_down(tmp_path: Path) -> None:
    g = guard(FakeStore(head=ObjectInfo(size=3, sha256=None)))  # a provider that drops our metadata
    for _ in range(3):
        await g.put("k", tmp_path / "f", SHA, 3)
    assert g.state == "down"
