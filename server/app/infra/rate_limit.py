"""In-process rate limits per client address (ADR 0006, plan 003 D2.2).

`failed` / `blocked` / `succeeded` count failures (sign-in); `hit` counts every attempt (registration,
authorization, joining). One server process serves the MVP; a multi-process deploy moves this to the database.
"""

import time
from collections import defaultdict, deque
from dataclasses import dataclass


class RateLimiter:
    MAX_TRACKED = 10_000  # bound memory when many addresses are counted

    def __init__(self, max_events: int, window_seconds: int) -> None:
        self.max_events = max_events
        self.window = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def blocked(self, address: str, now: float | None = None) -> bool:
        if address not in self._events:
            return False
        recent = self._recent(address, now)
        if not recent:
            del self._events[address]  # nothing left in the window: forget the address
            return False
        return len(recent) >= self.max_events

    def failed(self, address: str, now: float | None = None) -> None:
        if address not in self._events and len(self._events) >= self.MAX_TRACKED:
            self._events.pop(next(iter(self._events)))  # drop the oldest tracked address
        self._recent(address, now).append(now if now is not None else time.monotonic())

    def succeeded(self, address: str) -> None:
        self._events.pop(address, None)

    def hit(self, address: str, now: float | None = None) -> bool:
        """Count one attempt; False when the address has used up its attempts in the window."""
        if self.blocked(address, now):
            return False
        self.failed(address, now)
        return True

    def _recent(self, address: str, now: float | None) -> deque[float]:
        moment = now if now is not None else time.monotonic()
        entries = self._events[address]
        while entries and moment - entries[0] > self.window:
            entries.popleft()
        return entries


@dataclass
class RateLimits:
    """The limits of one process (tech design D2.2): sign-in failures, joins, registrations, authorizations."""

    login: RateLimiter
    join: RateLimiter
    register: RateLimiter
    authorize: RateLimiter

    @classmethod
    def default(cls, login_max_failures: int, login_window_seconds: int) -> "RateLimits":
        return cls(
            login=RateLimiter(login_max_failures, login_window_seconds),
            join=RateLimiter(10, 600),
            register=RateLimiter(20, 3600),
            authorize=RateLimiter(30, 600),
        )
