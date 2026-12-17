"""Storage rules without I/O (plan 002 D5)."""

import uuid

from app.modules.storage import domain


def test_backoff_doubles_caps_and_jitters_within_20_percent() -> None:
    assert domain.backoff(1, 30, 3600, 0.5) == 30
    assert domain.backoff(3, 30, 3600, 0.5) == 120
    assert domain.backoff(20, 30, 3600, 0.5) == 3600
    assert domain.backoff(1, 30, 3600, 0.0) == 24
    assert domain.backoff(1, 30, 3600, 0.9999) < 36


def test_upload_deadline_is_base_plus_size_at_the_floor_rate() -> None:
    assert domain.upload_deadline_seconds(0, 2 * 1024**2) == 30
    assert domain.upload_deadline_seconds(2 * 1024**3, 2 * 1024**2) == 30 + 1024


def test_object_key_has_no_names() -> None:
    ws = uuid.UUID("00000000-0000-0000-0000-000000000001")
    assert domain.object_key("devhub/prod", ws, "ab" + "c" * 62) == f"devhub/prod/{ws}/ab/ab{'c' * 62}"


def test_evictions_take_least_recently_read_down_to_90_percent() -> None:
    ws = uuid.uuid4()
    copies = [domain.CachedCopy(ws, f"{i}", 40, last_read=float(t)) for i, t in enumerate([5, 1, 3, 2])]
    assert domain.pick_evictions(copies, 160, 200) == []
    chosen = domain.pick_evictions(copies, 160, 100)  # down to 90
    assert [c.sha256 for c in chosen] == ["1", "3"]
