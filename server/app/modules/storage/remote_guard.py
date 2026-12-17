"""The one catch boundary in front of the remote store (tech design D2, D7).

Nothing a remote does can fail an upload: every call here returns an Outcome and never raises. An
ObjectStoreError, a deadline, a verify mismatch and any other exception (a bug in the adapter too) are all a
failure; three in a row mark the remote down, and while it is down calls are skipped at once until a probe
succeeds. Each failure is one structured log line with the store, the operation and the provider's code.
"""

import asyncio
import logging
import random
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

from app.modules.storage.domain import (
    FAILURES_TO_DOWN,
    PROBE_BASE_SECONDS,
    PROBE_CAP_SECONDS,
    backoff,
    upload_deadline_seconds,
)
from app.shared.ports import ObjectInfo, ObjectStore, ObjectStoreError

log = logging.getLogger("devhub.storage")
T = TypeVar("T")
GRACE_SECONDS = 5.0  # the adapter checks the deadline itself; this only bounds a call stuck in the SDK
HEAD_SECONDS = 30.0
REMOTE_THREADS = 4  # own pool: a slow remote never takes the threads local writes, scans and logins use
NOT_REMOTE_FAULTS = {"local_io", "busy"}  # this server's disk or pool, not the remote: never mark it down


@dataclass(frozen=True, slots=True)
class Outcome:
    ok: bool
    code: str | None = None  # failure: provider code, "deadline", "verify_mismatch", "skipped_down", ...
    info: ObjectInfo | None = None

    @property
    def error_text(self) -> str:
        return (self.code or "unknown")[:200]


class RemoteGuard:
    def __init__(
        self, store: ObjectStore | None, name: str, config_problem: str | None, min_bytes_per_second: float
    ) -> None:
        self.store = store
        self.name = name
        self.min_rate = min_bytes_per_second
        self.failures = 0
        self.configured = store is not None or config_problem is not None
        self.down = config_problem is not None
        self.last_error: str | None = config_problem
        self.last_success_at: datetime | None = None
        self.next_probe_at = 0.0
        self._probe_attempt = 0
        self._pool = ThreadPoolExecutor(max_workers=REMOTE_THREADS, thread_name_prefix="remote-store")
        self._running = 0  # calls holding a pool thread, including ones past their deadline

    @property
    def enabled(self) -> bool:
        return self.configured

    @property
    def state(self) -> str:
        if not self.enabled:
            return "disabled"
        return "down" if self.down else "up"

    @property
    def usable(self) -> bool:
        return self.store is not None and not self.down

    async def put(self, key: str, path: Path, sha256: str, size: int) -> Outcome:
        """Upload, then read the object's size and SHA-256 metadata back; ok only when both match."""
        store = self.store
        if store is None or self.down:
            return Outcome(False, "skipped_down" if self.enabled else "disabled")
        seconds = upload_deadline_seconds(size, self.min_rate)
        deadline = time.monotonic() + seconds
        put = lambda: store.put_object_file(key, path, sha256, size, deadline)  # noqa: E731
        sent = await self._call("put", put, seconds, verified_later=True)
        if not sent.ok:
            return sent
        return await self.verify(key, sha256, size)

    async def verify(self, key: str, sha256: str, size: int, count_mismatch: bool = True) -> Outcome:
        """`count_mismatch=False` for `storage verify`: a wrong object in a copied bucket is a finding to
        report, not a sign the remote is down."""
        store = self.store
        if store is None or self.down:
            return Outcome(False, "skipped_down" if self.enabled else "disabled")
        head = await self._call("head", lambda: store.head_object_info(key), HEAD_SECONDS, verified_later=True)
        if not head.ok:
            return head
        if head.info is None or head.info.size != size or head.info.sha256 != sha256:
            return self._failed("verify", "verify_mismatch", count=count_mismatch)
        self._succeeded()  # only a verified object counts as the remote working
        return head

    async def fetch(self, key: str, target: Path, size: int) -> Outcome:
        """Download into `target`; the caller checks the SHA-256 before using it."""
        store = self.store
        if store is None or self.down:
            return Outcome(False, "skipped_down" if self.enabled else "disabled")
        seconds = upload_deadline_seconds(size, self.min_rate)
        deadline = time.monotonic() + seconds
        return await self._call("get", lambda: store.get_object_file(key, target, deadline), seconds)

    async def probe_if_due(self) -> bool:
        """While down: one probe when its backoff has passed. Returns whether the remote is up now."""
        store = self.store
        if store is None:
            return False
        if not self.down:
            return True
        if time.monotonic() < self.next_probe_at:
            return False
        result = await self._call("probe", store.probe_bucket, HEAD_SECONDS)
        if not result.ok:
            self._probe_attempt += 1
            self.next_probe_at = time.monotonic() + backoff(
                self._probe_attempt,
                PROBE_BASE_SECONDS,
                PROBE_CAP_SECONDS,
                random.random(),  # noqa: S311
            )
        return result.ok

    async def probe_now(self) -> Outcome:
        """One probe regardless of the state (the `storage check` command)."""
        store = self.store
        if store is None:
            return Outcome(False, self.last_error or "disabled")
        return await self._call("probe", store.probe_bucket, HEAD_SECONDS)

    async def _call(
        self, operation: str, call: Callable[[], T], seconds: float, verified_later: bool = False
    ) -> Outcome:
        if self._running >= REMOTE_THREADS:  # every thread is held by a slow call: fall back at once
            return self._failed(operation, "busy", count=False)
        self._running += 1
        future = asyncio.get_running_loop().run_in_executor(self._pool, call)
        future.add_done_callback(self._released)
        try:
            value = await asyncio.wait_for(asyncio.shield(future), seconds + GRACE_SECONDS)
        except ObjectStoreError as exc:
            return self._failed(operation, exc.code, detail=exc.message, count=exc.code not in NOT_REMOTE_FAULTS)
        except TimeoutError:
            return self._failed(operation, "deadline")
        except Exception as exc:  # a bug in the adapter must not fail an upload either
            log.exception("remote store raised an unexpected error", extra={"fields": {"store": self.name}})
            return self._failed(operation, type(exc).__name__)
        if not verified_later:
            self._succeeded()
        return Outcome(True, info=value if isinstance(value, ObjectInfo) else None)

    def _released(self, future: "asyncio.Future[Any]") -> None:
        self._running -= 1
        if not future.cancelled():
            future.exception()  # a call that ended after its deadline: its error was already reported

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)

    def _succeeded(self) -> None:
        if self.down:
            log.info("remote store is up again", extra={"fields": {"store": self.name}})
        self.failures, self.down, self._probe_attempt = 0, False, 0
        self.last_success_at = datetime.now(UTC)

    def _failed(self, operation: str, code: str, detail: str = "", count: bool = True) -> Outcome:
        self.last_error = f"{operation}: {code}" + (f" ({detail})" if detail else "")
        self.last_error = self.last_error[:200]
        log.warning(
            "storage.remote_failed",
            extra={"fields": {"store": self.name, "operation": operation, "code": code, "failures": self.failures + 1}},
        )
        if count:
            self.failures += 1
            if self.failures >= FAILURES_TO_DOWN and not self.down:
                self.down = True
                self.next_probe_at = time.monotonic() + PROBE_BASE_SECONDS
                log.warning("remote store marked down", extra={"fields": {"store": self.name}})
        return Outcome(False, code)
