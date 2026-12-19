"""Users of a project (AC-2, D5.7): list, roles, remove, leave, and the last owner."""

import asyncio

from tests.integration.conftest import Hub
from tests.integration.helpers import P, add_user, push_run, set_creates_folders, standard_project


async def _ids(client) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {u["name"]: u["user_id"] for u in (await client.get(f"{P}/users")).json()}


async def test_list_shows_roles_devices_and_last_active(hub: Hub) -> None:
    an, _, test, _, _ = await standard_project(hub)
    await push_run(test, "smoke", None, {"a.log": b"x\n"})
    first, second = (await an.get(f"{P}/users")).json()
    assert (first["name"], first["role"], first["is_you"], first["devices"]) == ("An Tran", "owner", True, ["dev-pc"])
    assert (second["name"], second["role"], second["is_you"], second["devices"]) == (
        "Binh Le",
        "member",
        False,
        ["test-pc"],
    )
    assert second["last_active_at"]


async def test_role_change_gives_and_takes_rights_at_once(hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    await set_creates_folders(dev, False)  # then only owners create folders explicitly
    binh = (await _ids(an))["Binh Le"]
    assert (await test.post(f"{P}/folders", json={"path": "tmp"})).status_code == 403
    changed = await an.put(f"{P}/users/{binh}", json={"role": "owner"})
    assert {u["name"]: u["role"] for u in changed.json()} == {"An Tran": "owner", "Binh Le": "owner"}
    assert (await test.post(f"{P}/folders", json={"path": "tmp"})).status_code == 201
    web, device = await hub.sign_in("binh@example.com"), test
    assert "manage_users" in (await web.get(P)).json()["permissions"]
    on_device = (await device.get(P)).json()["permissions"]
    assert "manage_structure" in on_device and not {"manage_users", "delete_project"} & set(on_device)


async def test_removed_user_loses_access_and_history_stays(hub: Hub) -> None:
    an, _, test, _, _ = await standard_project(hub)
    await push_run(test, "smoke", None, {"a.log": b"x\n"})
    binh = (await _ids(an))["Binh Le"]
    left = await an.delete(f"{P}/users/{binh}")
    assert [u["name"] for u in left.json()] == ["An Tran"]
    assert (await test.get(f"{P}/tree")).status_code == 404
    assert (await an.get(f"{P}/runs")).json()["runs"][0]["pushed_by"] == "Binh Le @ test-pc"
    assert (await an.delete(f"{P}/users/{binh}")).status_code == 404


async def test_member_cannot_manage_users(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    binh = await hub.sign_in("binh@example.com")
    owner_id = (await _ids(an))["An Tran"]
    assert (await binh.put(f"{P}/users/{owner_id}", json={"role": "member"})).status_code == 403
    assert (await binh.delete(f"{P}/users/{owner_id}")).status_code == 403
    assert (await binh.get(f"{P}/users")).status_code == 200


async def test_a_project_keeps_an_owner(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    me = (await _ids(an))["An Tran"]
    for answer in (
        await an.put(f"{P}/users/{me}", json={"role": "member"}),
        await an.delete(f"{P}/users/{me}"),
        await an.post(f"{P}/leave"),
    ):
        assert answer.status_code == 409 and answer.json()["error"]["details"]["reason"] == "last_owner"


async def test_leave_and_own_removal(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    ids = await _ids(an)
    await an.put(f"{P}/users/{ids['Binh Le']}", json={"role": "owner"})
    own = await an.delete(f"{P}/users/{ids['An Tran']}")
    assert own.status_code == 409 and own.json()["error"]["details"]["reason"] == "use_leave"
    assert (await an.post(f"{P}/leave")).status_code == 204
    assert (await an.get(P)).status_code == 404
    binh = await hub.sign_in("binh@example.com")
    actions = [e["action"] for e in (await binh.get(f"{P}/activity")).json()["entries"]]
    assert actions[0] == "leave_project" and "set_role" in actions


async def test_two_owners_leaving_at_once_keep_one(hub: Hub) -> None:
    an, _, _, _, _ = await standard_project(hub)
    chi = await hub.user("chi@example.com", "Chi Pham")
    await add_user(an, chi, "owner")
    answers = await asyncio.gather(an.post(f"{P}/leave"), chi.post(f"{P}/leave"))
    assert sorted(a.status_code for a in answers) == [204, 409]
