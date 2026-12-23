"""ADR 0020: move files to another path (one revision, history kept) and delete a build or a run (owner, ADR 0032)."""

from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project


async def _paths(client, **params) -> list[str]:  # type: ignore[no-untyped-def]
    tree = (await client.get(f"{P}/tree", params=params)).json()
    return sorted(f["path"] for f in tree["files"])


async def test_move_keeps_content_and_history_in_one_revision(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/a.md": (b"# A\n", None), "bench-notes/n.md": (b"x\n", None)})
    moved = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/a.md", "to_path": "bench-notes/a.md"}], "client_key": "move-key-1"},
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["revision"] == 2
    assert await _paths(dev) == ["bench-notes/a.md", "bench-notes/n.md"]
    assert await _paths(dev, revision=1) == ["bench-notes/n.md", "knowledge/a.md"]  # the old revision is intact
    raw = await dev.get(f"{P}/files/raw", params={"path": "bench-notes/a.md"})
    assert raw.content == b"# A\n"
    # A retry with the same client_key answers the stored revision and stores nothing again.
    again = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/a.md", "to_path": "bench-notes/a.md"}], "client_key": "move-key-1"},
    )
    assert again.status_code == 200 and again.json()["revision"] == 2


async def test_move_is_refused_by_the_push_rules(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(
        dev,
        {
            "knowledge/a.md": (b"# A\n", None),
            "bench-notes/a.md": (b"other\n", None),
            "bench-notes/b.txt": (b"t\n", None),
        },
    )
    exists = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/a.md", "to_path": "bench-notes/a.md"}], "client_key": "move-key-2"},
    )
    assert exists.status_code == 409 and exists.json()["error"]["details"]["problems"][0]["code"] == "stale_base"
    wrong_type = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "bench-notes/b.txt", "to_path": "knowledge/b.txt"}], "client_key": "move-key-3"},
    )
    assert wrong_type.status_code == 422
    assert wrong_type.json()["error"]["details"]["problems"][0]["code"] == "type_not_allowed"
    gone = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/none.md", "to_path": "knowledge/x.md"}], "client_key": "move-key-4"},
    )
    assert gone.status_code == 404
    same = await dev.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/a.md", "to_path": "knowledge/a.md"}], "client_key": "move-key-5"},
    )
    assert same.json()["error"]["details"]["problems"][0]["code"] == "move_to_itself"
    member = await test.post(
        f"{P}/files:move",
        json={"moves": [{"from_path": "knowledge/a.md", "to_path": "knowledge/c.md"}], "client_key": "move-key-6"},
    )
    assert member.status_code == 403
    assert await _paths(dev) == ["bench-notes/a.md", "bench-notes/b.txt", "knowledge/a.md"]  # nothing moved


async def test_owner_deletes_a_run_and_its_number_stays_taken(hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    assert (await push_run(test, "first", None, {"a.log": b"ERROR x\n"})).status_code == 201
    denied = await test.delete(f"{P}/runs/1")
    assert denied.status_code == 403
    by_device = await dev.delete(f"{P}/runs/1")  # an owner's agent does not erase evidence
    assert by_device.json()["error"]["details"]["reason"] == "web_session_required"
    assert (await an.delete(f"{P}/runs/1")).status_code == 204
    assert (await dev.get(f"{P}/runs/1")).status_code == 404
    assert (await an.delete(f"{P}/runs/1")).status_code == 404
    second = await push_run(test, "second", None, {"a.log": b"ok\n"})
    assert second.json()["number"] == 2  # ADR 0025: the number of a deleted run is never used again
    entries = (await dev.get(f"{P}/activity")).json()["entries"]
    assert any(e["action"] == "delete_run" for e in entries)


async def test_delete_build_keeps_its_runs_and_refuses_a_pinned_one(hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    assert (await publish(dev, "1.0.0", {"Setup.msi": b"MZ"})).status_code == 201
    assert (await push_run(test, "r", "1.0.0", {"a.log": b"ok\n"})).status_code == 201
    assert (await test.delete(f"{P}/builds/1.0.0")).status_code == 403
    assert (await dev.post(f"{P}/builds/1.0.0/pin", json={"pinned": True})).status_code == 200
    assert (await dev.delete(f"{P}/builds/1.0.0")).status_code == 403
    pinned = await an.delete(f"{P}/builds/1.0.0")
    assert pinned.status_code == 409 and "Unpin" in pinned.json()["error"]["fix"]
    assert (await dev.post(f"{P}/builds/1.0.0/pin", json={"pinned": False})).status_code == 200
    assert (await an.delete(f"{P}/builds/1.0.0")).status_code == 204
    assert (await dev.get(f"{P}/builds/1.0.0")).status_code == 404
    run = (await dev.get(f"{P}/runs/1")).json()
    assert run["build"] is None  # the run stays, unlinked
