"""Storage rules without I/O (tech design D5): retry backoff, upload deadline, object keys, cache choice."""

from dataclasses import dataclass
from uuid import UUID

LOCAL, REMOTE = "local", "remote"  # blobs.store: where the durable copy is
SYNC_BASE_SECONDS, SYNC_CAP_SECONDS = 30.0, 3600.0
PROBE_BASE_SECONDS, PROBE_CAP_SECONDS = 30.0, 600.0
FAILURES_TO_DOWN = 3
DEADLINE_BASE_SECONDS = 30.0
CACHE_LOW_WATER = 0.9  # evict down to 90 % of the budget
JITTER = 0.2


def backoff(attempt: int, base: float, cap: float, random_unit: float) -> float:
    """Seconds before try number `attempt` (1 = first retry): base × 2^(attempt-1), capped, ±20 % jitter.

    `random_unit` is a number in [0, 1) from the caller, so the rule stays testable."""
    raw = min(cap, base * 2 ** max(0, attempt - 1))
    return raw * (1 - JITTER + 2 * JITTER * random_unit)


def upload_deadline_seconds(size: int, min_bytes_per_second: float) -> float:
    """Time allowed for one remote upload: 30 s plus the size at the slowest accepted rate."""
    return DEADLINE_BASE_SECONDS + size / min_bytes_per_second


def object_key(key_root: str, workspace_id: UUID, sha256: str) -> str:
    """`<prefix>/<environment>/<workspace>/<sha[0:2]>/<sha>`: no file name, no project name."""
    return f"{key_root}/{workspace_id}/{sha256[:2]}/{sha256}"


@dataclass(frozen=True, slots=True)
class CachedCopy:
    workspace_id: UUID
    sha256: str
    size: int
    last_read: float  # file modification time, touched on every read


def pick_evictions(copies: list[CachedCopy], cache_bytes: int, budget: int) -> list[CachedCopy]:
    """Least recently read copies to drop until the cache is at 90 % of its budget; none while within it."""
    if cache_bytes <= budget:
        return []
    target, chosen = int(budget * CACHE_LOW_WATER), []
    for copy in sorted(copies, key=lambda c: c.last_read):
        if cache_bytes <= target:
            break
        chosen.append(copy)
        cache_bytes -= copy.size
    return chosen
