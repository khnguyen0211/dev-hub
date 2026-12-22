"""ADR 0025: the number of a deleted run is never given to another run (plan 009 FR-2)."""

import asyncio
import json

from tests.integration.conftest import Hub, key
from tests.integration.helpers import P, push_run, standard_project
from tests.integration.migration_support import sql

LOG = {"a.log": b"ok\n"}


async def _number(client, name: str) -> int:  # type: ignore[no-untyped-def]
    answer = await push_run(client, name, None, LOG)
    assert answer.status_code == 201, answer.text
    return int(answer.json()["number"])


async def test_run_numbers_are_never_reused(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert await _number(test, "one") == 1
    assert (await dev.delete(f"{P}/runs/1")).status_code == 204
    assert await _number(test, "two") == 2  # the newest was deleted: its number is not free again
    assert await _number(test, "three") == 3
    assert (await dev.delete(f"{P}/runs/2")).status_code == 204  # an older one: nothing moves
    assert await _number(test, "four") == 4
    numbers = [r["number"] for r in (await dev.get(f"{P}/runs")).json()["runs"]]
    assert numbers == [4, 3]


async def test_two_pushes_at_once_get_two_numbers(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    numbers = await asyncio.gather(*(_number(c, f"run {i}") for i, c in enumerate([dev, test] * 3)))
    assert sorted(numbers) == [1, 2, 3, 4, 5, 6]


async def test_a_refused_and_a_repeated_push_take_no_number(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await push_run(test, "bad", "9.9.9", LOG)).status_code == 404  # no such build
    meta = {"name": "once", "client_key": key(), "status": "pass"}
    for _ in range(2):
        sent = await test.post(f"{P}/runs", files={"meta": (None, json.dumps(meta)), "file0": ("a.log", b"ok\n")})
        assert sent.status_code == 201 and sent.json()["number"] == 1
    assert await _number(dev, "next") == 2


async def test_a_counter_behind_the_newest_run_catches_up(hub: Hub) -> None:
    """After a rollback the old code writes runs without the counter; the new code must not collide with them."""
    _, dev, _, _, _ = await standard_project(hub)
    for name in ("one", "two", "three"):
        await _number(dev, name)
    await sql("update projects set last_run_number = 1")
    assert await _number(dev, "four") == 4
