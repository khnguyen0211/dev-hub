"""System clock (the Clock port); tests pass a fixed clock instead."""

from datetime import UTC, datetime


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)
