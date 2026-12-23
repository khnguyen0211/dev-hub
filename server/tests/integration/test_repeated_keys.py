"""ADR 0030: a client_key gives the first result only to the same user sending the same thing; all else is refused."""

import json
import uuid

import httpx
import pytest

from tests.integration.conftest import Hub
from tests.integration.helpers import P, add_user, manifest_parts, publish, push, standard_project

KEY = "bench-note-1"  # agents invent such keys


async def _run(client: httpx.AsyncClient, files: dict[str, bytes], **meta: object) -> httpx.Response:
    whole = {"name": "bench", "client_key": KEY, "status": "fail", "summary": "s", "environment": {"os": "11"}, **meta}
    parts: dict = {"meta": (None, json.dumps(whole))}  # type: ignore[type-arg]
    parts |= {f"file{i}": (name, content) for i, (name, content) in enumerate(files.items())}
    return await client.post(f"{P}/runs", files=parts)


def _refused(answer: httpx.Response, stored: str) -> str:
    assert answer.status_code == 409, answer.text
    error = answer.json()["error"]
    assert error["code"] == "conflict" and error["details"]["reason"] == "client_key_used"
    assert stored in error["cause"] and "new client_key" in error["fix"]
    return str(error["cause"])


async def test_another_users_run_under_a_used_key_is_refused_and_not_lost_silently(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    assert (await _run(dev, {"a.log": b"An\n"})).json()["number"] == 1
    _refused(await _run(test, {"b.log": b"Binh\n"}, name="other"), "run #1")
    _refused(await _run(test, {"a.log": b"An\n"}), "run #1")  # even the same content: it would carry An's name
    again = await _run(test, {"b.log": b"Binh\n"}, name="other", client_key=uuid.uuid4().hex)
    assert again.status_code == 201 and again.json()["number"] == 2


@pytest.mark.parametrize(
    ("change", "files", "named"),
    [
        ({"name": "bench 2"}, {"a.log": b"one\n"}, "name"),
        ({"status": "pass"}, {"a.log": b"one\n"}, "status"),
        ({"summary": "other"}, {"a.log": b"one\n"}, "summary"),
        ({"environment": {"os": "10"}}, {"a.log": b"one\n"}, "environment"),
        ({"build": "1.0.0"}, {"a.log": b"one\n"}, "build"),
        ({}, {"a.log": b"two\n"}, "files"),
        ({}, {"b.log": b"one\n"}, "files"),
        ({}, {"a.log": b"one\n", "b.log": b"x\n"}, "files"),
    ],
)
async def test_another_run_of_one_user_is_refused_naming_what_differs(hub: Hub, change, files, named) -> None:  # type: ignore[no-untyped-def]
    _, dev, _, _, _ = await standard_project(hub)
    assert (await publish(dev, "1.0.0", {"a.msi": b"MZ"})).status_code == 201
    assert (await _run(dev, {"a.log": b"one\n"})).status_code == 201
    assert f"({named})" in _refused(await _run(dev, files, **change), "run #1")
    assert len((await dev.get(f"{P}/runs")).json()["runs"]) == 1


async def test_the_same_run_again_is_the_first_one_also_from_another_device(hub: Hub) -> None:
    an, dev, _, _, _ = await standard_project(hub)
    laptop, _ = await hub.device(an, "laptop")
    first = await _run(dev, {"b.log": b"2\n", "a.log": b"1\n"})
    for client, files in ((dev, {"b.log": b"2\n", "a.log": b"1\n"}), (laptop, {"a.log": b"1\n", "b.log": b"2\n"})):
        again = await _run(client, files)
        assert again.status_code == 201 and again.json() == first.json()


async def test_a_build_under_a_used_key(hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    first = await publish(dev, "1.0.0", {"a.msi": b"MZ"}, key=KEY)
    assert (await publish(dev, "1.0.0", {"a.msi": b"MZ"}, key=KEY)).json() == first.json()
    assert "(version)" in _refused(await publish(dev, "1.0.1", {"a.msi": b"MZ"}, key=KEY), "build 1.0.0")
    assert "(files)" in _refused(await publish(dev, "1.0.0", {"a.msi": b"MZ2"}, key=KEY), "build 1.0.0")
    _refused(await publish(test, "2.0.0", {"b.msi": b"MZ"}, key=KEY), "build 1.0.0")
    assert [b["version"] for b in (await an.get(f"{P}/builds")).json()] == ["1.0.0"]


async def test_a_push_under_a_used_key(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/old.md": (b"old", None)})
    sent = {"knowledge/old.md": (b"old", 1), "knowledge/a.md": (b"A", None)}  # one file unchanged, one new
    first = await push(dev, sent, client_key=KEY)
    assert first.json()["revision"] == 2
    await push(dev, {"knowledge/old.md": (b"newer", 1)})  # what came later does not make the repeat another push
    assert (await push(dev, sent, client_key=KEY)).json()["revision"] == 2
    for other in (
        {"knowledge/old.md": (b"old", 1), "knowledge/a.md": (b"B", None)},
        {**sent, "knowledge/b.md": (b"B", None)},
        {"knowledge/b.md": (b"B", None)},
        {"knowledge/old.md": (b"lost?", 1), "knowledge/a.md": (b"A", None)},
    ):
        assert "(files)" in _refused(await push(dev, other, client_key=KEY), "revision r2")
    _refused(await push(test, {"knowledge/b.md": (b"B", None)}, client_key=KEY), "revision r2")
    _refused(await push(test, sent, client_key=KEY), "revision r2")
    renamed = manifest_parts(sent, client_key=KEY)
    renamed["manifest"] = (None, json.dumps({**json.loads(renamed["manifest"][1]), "message": "other"}))
    assert "(message)" in _refused(await dev.post(f"{P}/pushes", files=renamed), "revision r2")


async def test_the_same_content_over_a_newer_version_is_another_push(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    path = "knowledge/a.md"
    await push(dev, {path: (b"start", None), "knowledge/same.md": (b"S", None)})
    assert (await push(dev, {path: (b"A", 1)}, client_key=KEY)).json()["revision"] == 2
    looked_first = await push(dev, {path: (b"A", 2)}, client_key=KEY)  # it read the file and found its own content
    assert looked_first.json()["revision"] == 2
    await push(dev, {path: (b"B", 2)})
    assert "(files)" in _refused(await push(dev, {path: (b"A", 3)}, client_key=KEY), "revision r2")
    assert (await push(dev, {path: (b"A", 1)}, client_key=KEY)).json()["revision"] == 2  # late, but the first call

    mixed = {"knowledge/new.md": (b"N", None), "knowledge/same.md": (b"S", 1)}
    assert (await push(dev, mixed, client_key="bench-note-2")).json()["revision"] == 4
    await push(dev, {"knowledge/same.md": (b"T", 1)})
    back = {"knowledge/new.md": (b"N", None), "knowledge/same.md": (b"S", 2)}
    _refused(await push(dev, back, client_key="bench-note-2"), "revision r4")
    as_new = {"knowledge/new.md": (b"N", None), "knowledge/same.md": (b"S", None)}  # refused then, so no repeat of it
    _refused(await push(dev, as_new, client_key="bench-note-2"), "revision r4")


async def test_a_move_with_its_targets_swapped_is_another_move(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    await push(dev, {f"knowledge/{n}.md": (n.encode(), None) for n in "ab"})

    async def move(a: str, b: str) -> httpx.Response:
        pairs = (("a", a), ("b", b))
        moves = [{"from_path": f"knowledge/{s}.md", "to_path": f"bench-notes/{t}.md"} for s, t in pairs]
        return await dev.post(f"{P}/files:move", json={"moves": moves, "client_key": KEY})

    assert (await move("x", "y")).json()["revision"] == 2
    assert (await move("x", "y")).json()["revision"] == 2
    _refused(await move("y", "x"), "revision r2")


async def test_a_move_and_a_delete_under_a_used_key(hub: Hub) -> None:
    an, dev, _, _, _ = await standard_project(hub)
    chi = await hub.user("chi@example.com", "Chi Pham")
    await add_user(an, chi, "owner")
    await push(dev, {f"knowledge/{n}.md": (n.encode(), None) for n in "abcd"})

    async def move(client: httpx.AsyncClient, source: str, target: str) -> httpx.Response:
        moves = [{"from_path": f"knowledge/{source}.md", "to_path": f"bench-notes/{target}.md"}]
        return await client.post(f"{P}/files:move", json={"moves": moves, "client_key": "move-the-notes"})

    async def delete(client: httpx.AsyncClient, *names: str, key: str = "delete-the-notes") -> httpx.Response:
        paths = [f"knowledge/{n}.md" for n in names]
        return await client.post(f"{P}/files:delete", json={"paths": paths, "client_key": key})

    assert (await move(dev, "a", "a")).json()["revision"] == 2
    assert (await move(dev, "a", "a")).json()["revision"] == 2
    _refused(await move(dev, "b", "b"), "revision r2")
    _refused(await move(dev, "a", "z"), "revision r2")
    _refused(await move(chi, "a", "a"), "revision r2")
    _refused(await delete(dev, "a", key="move-the-notes"), "revision r2")
    assert (await delete(dev, "b")).json()["revision"] == 3
    assert (await delete(dev, "b")).json()["revision"] == 3
    _refused(await delete(dev, "c"), "revision r3")
    _refused(await delete(dev, "b", "c"), "revision r3")
    _refused(await delete(chi, "b"), "revision r3")
    left = [f["path"] for f in (await dev.get(f"{P}/tree")).json()["files"]]
    assert left == ["bench-notes/a.md", "knowledge/c.md", "knowledge/d.md"]
