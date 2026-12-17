"""In-process login limiter: N failures per client address in a sliding window (ADR 0006).

One server process serves the MVP; a multi-process deploy moves this to the database (noted in the plan).
"""

import time
from collections import defaultdict, deque


class LoginLimiter:
    def __init__(self, max_failures: int, window_seconds: int) -> None:
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    MAX_TRACKED = 10_000  # bound memory when many addresses fail

    def blocked(self, address: str, now: float | None = None) -> bool:
        if address not in self._failures:
            return False
        recent = self._recent(address, now)
        if not recent:
            del self._failures[address]  # no failure left in the window: forget the address
            return False
        return len(recent) >= self.max_failures

    def failed(self, address: str, now: float | None = None) -> None:
        if address not in self._failures and len(self._failures) >= self.MAX_TRACKED:
            self._failures.pop(next(iter(self._failures)))  # drop the oldest tracked address
        self._recent(address, now).append(now if now is not None else time.monotonic())

    def succeeded(self, address: str) -> None:
        self._failures.pop(address, None)

    def _recent(self, address: str, now: float | None) -> deque[float]:
        moment = now if now is not None else time.monotonic()
        entries = self._failures[address]
        while entries and moment - entries[0] > self.window:
            entries.popleft()
        return entries
