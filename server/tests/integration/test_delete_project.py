"""Deleting a project (owner decision 2026-12-17: hard delete of the project's rows, blobs kept for a later
clean-up): only an owner, in a web session, with the project name typed as confirmation."""

from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project


async def _filled_project(hub: Hub):  # type: ignore[no-untyped-def]
    owner, dev, test, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/flow.md": (b"# Flow\n", None)})).is_success
    assert (await publish(dev, "1.0.0", {"Setup.msi": b"MSI"})).is_success
    assert (await push_run(test, "smoke", "1.0.0", {"run.log": b"ERROR boom\n"})).is_success
    return owner, dev, test


async def test_owner_deletes_project_with_its_files_builds_and_runs(hub: Hub) -> None:
    owner, dev, _ = await _filled_project(hub)
    response = await owner.delete(P, params={"confirm": "sample-project"})
    assert response.status_code == 204, response.text
    assert (await owner.get(P)).status_code == 404
    assert all(p["name"] != "sample-project" for p in (await owner.get("/api/v1/projects")).json())
    # The name is free again and the new project starts empty.
    assert (await dev.post("/api/v1/projects", json={"name": "sample-project"})).status_code == 201
    assert (await dev.get(f"{P}/builds")).json() == []
    assert (await dev.get(f"{P}/runs")).json()["runs"] == []


async def test_delete_needs_the_exact_project_name(hub: Hub) -> None:
    owner, _, _ = await _filled_project(hub)
    for wrong in ("sample", "Sample-Project", ""):
        refused = await owner.delete(P, params={"confirm": wrong})
        assert refused.status_code == 422, (wrong, refused.text)
        assert refused.json()["error"]["code"] == "invalid_input"
    missing = await owner.delete(P)
    assert missing.status_code == 422
    assert (await owner.get(P)).status_code == 200


async def test_devices_cannot_delete_a_project_even_an_owners_device(hub: Hub) -> None:
    _, dev, test = await _filled_project(hub)
    for device in (dev, test):
        refused = await device.delete(P, params={"confirm": "sample-project"})
        assert refused.status_code == 403, refused.text
    assert (await dev.get(P)).status_code == 200


async def test_delete_unknown_project_is_not_found(hub: Hub) -> None:
    owner = await hub.admin()
    response = await owner.delete("/api/v1/projects/nothing-here", params={"confirm": "nothing-here"})
    assert response.status_code == 404
