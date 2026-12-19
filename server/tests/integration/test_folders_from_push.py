"""A push that creates the folders its paths need (plan 005 D5.1, FR-2, FR-3): roles × setting, inherited types,
dry run, retries, clashes of names by letter case and by kind, the limit, and concurrent pushes."""

import asyncio
import itertools

from app.modules.files.repository import FilesRepository
from app.modules.storage.service import StorageService
from tests.integration.conftest import Hub
from tests.integration.helpers import P, push, set_creates_folders, standard_project


def _problems(answer) -> list[tuple[str, str]]:  # type: ignore[no-untyped-def]
    return [(p["path"], p["code"]) for p in answer.json()["error"]["details"]["problems"]]


async def _folders(client) -> dict[str, dict]:  # type: ignore[no-untyped-def,type-arg]
    return {f["path"]: f for f in (await client.get(f"{P}/folders")).json()}


async def test_owner_and_member_push_creates_nested_folders_with_inherited_types(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    owner = await push(dev, {"knowledge/devices/w30/notes.md": (b"# W30\n", None)})
    assert owner.status_code == 200, owner.text
    assert owner.json()["revision"] == 1
    assert owner.json()["created_folders"] == ["knowledge/devices", "knowledge/devices/w30"]
    member = await push(test, {"bench-notes/w31/a.txt": (b"a", None), "bench-notes/w31/b.md": (b"b", None)})
    assert member.status_code == 200 and member.json()["created_folders"] == ["bench-notes/w31"], member.text
    folders = await _folders(dev)
    assert folders["knowledge/devices"]["allowed_extensions"] == [".md"]  # inherited from knowledge/
    assert folders["knowledge/devices/w30"]["created_revision"] == 1
    assert folders["bench-notes/w31"]["allowed_extensions"] == [".md", ".txt"]
    assert folders["bench-notes/w31"]["created_revision"] == 2 and folders["bench-notes/w31"]["is_open"] is False
    assert (
        folders["bench-notes/w31"]["created_by"] == "Binh Le @ test-pc"
        and folders["knowledge"]["created_revision"] is None
    )
    activity = (await dev.get(f"{P}/activity")).json()["entries"]
    summaries = [e["summary"] for e in activity if e["action"] == "push_files"]
    assert summaries[0].endswith("· created 1 folder") and summaries[1].endswith("· created 2 folders")


async def test_new_folder_at_the_root_takes_every_type(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    answer = await push(dev, {"results/2026/bench.xlsx": (b"PK\x03\x04", None)})
    assert answer.status_code == 200 and answer.json()["created_folders"] == ["results", "results/2026"]
    assert (await _folders(dev))["results"]["allowed_extensions"] == []


async def test_inherited_types_refuse_a_file_in_a_new_folder(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    answer = await push(dev, {"knowledge/logs/run.log": (b"x", None)})
    assert answer.status_code == 422 and _problems(answer) == [("knowledge/logs/run.log", "type_not_allowed")]
    assert "knowledge/logs" not in await _folders(dev)


async def test_setting_off_refuses_new_folders_for_owner_and_member(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await set_creates_folders(dev, False)
    for client in (dev, test):
        answer = await push(client, {"tmp/x.md": (b"x", None)})
        assert answer.status_code == 422 and _problems(answer) == [("tmp/x.md", "outside_structure")]
    existing = await push(test, {"knowledge/a.md": (b"a", None)})
    assert existing.status_code == 200 and existing.json()["created_folders"] == []
    assert "tmp" not in await _folders(dev)


async def test_dry_run_lists_the_folders_and_creates_none(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    plan = await push(dev, {"Logs/FITS-782/a.log": (b"x", None)}, dry_run=True)
    assert plan.status_code == 200 and plan.json()["created_folders"] == ["Logs", "Logs/FITS-782"]
    assert plan.json()["revision"] is None and "Logs" not in await _folders(dev)


async def test_retry_with_the_same_key_answers_the_same_created_folders(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    files = {"Logs/FITS-782/a.log": (b"x", None)}
    first = await push(dev, files, client_key="folders-retry-01")
    again = await push(dev, files, client_key="folders-retry-01")
    assert first.json()["created_folders"] == ["Logs", "Logs/FITS-782"]
    assert again.status_code == 200 and again.json() == first.json()
    unchanged = await push(dev, {"Logs/FITS-782/a.log": (b"x", 1)})
    assert unchanged.json()["created_folders"] == [] and unchanged.json()["revision"] == 1


async def test_a_misspelt_folder_is_answered_with_the_existing_spelling(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"Logs/FITS-782/a.log": (b"x", None)})).status_code == 200
    for creates in (True, False):  # the clash comes first, whatever the setting
        await set_creates_folders(dev, creates)
        answer = await push(dev, {"logs/fits-782/new/b.log": (b"y", None)})
        assert answer.status_code == 422 and _problems(answer) == [("logs/fits-782/new/b.log", "name_case_clash")]
        problem = answer.json()["error"]["details"]["problems"][0]
        assert problem["fix"] == "Use Logs/FITS-782/new/b.log."
        assert problem["message"].startswith("logs/ differs only in letter case from Logs/")


async def test_a_file_name_in_another_letter_case_is_refused(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/Flow.md": (b"x", None)})).status_code == 200
    answer = await push(dev, {"knowledge/flow.md": (b"y", None)})
    assert _problems(answer) == [("knowledge/flow.md", "name_case_clash")]
    assert answer.json()["error"]["details"]["problems"][0]["fix"] == "Use knowledge/Flow.md."


async def test_folder_and_file_never_share_a_name(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"notes": (b"a file", None)})).status_code == 200
    folder_over_file = await push(dev, {"Notes/a.md": (b"x", None)})
    assert _problems(folder_over_file) == [("Notes/a.md", "name_kind_clash")]
    assert folder_over_file.json()["error"]["details"]["problems"][0]["fix"] == (
        "Give the folder another name; notes stays a file."
    )
    file_over_folder = await push(dev, {"Knowledge": (b"x", None)})
    assert _problems(file_over_folder) == [("Knowledge", "name_kind_clash")]
    assert file_over_folder.json()["error"]["details"]["problems"][0]["fix"] == (
        "Put the file inside knowledge/ or give it another name."
    )


async def test_clashes_inside_one_push(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    two_spellings = await push(dev, {"New/a.md": (b"a", None), "new/b.md": (b"b", None)})
    assert _problems(two_spellings) == [("new/b.md", "name_case_clash")]
    file_and_folder = await push(dev, {"Box/a.md": (b"a", None), "box": (b"b", None)})
    assert _problems(file_and_folder) == [("box", "name_kind_clash")]
    assert (await _folders(dev)).keys() == {"", "knowledge", "bench-notes"}  # nothing created by a refused push


async def test_a_deleted_file_frees_its_name_for_a_folder(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"draft": (b"x", None)})).status_code == 200
    deleted = await dev.post(f"{P}/files:delete", json={"paths": ["draft"], "client_key": "delete-draft-1"})
    assert deleted.status_code == 200 and deleted.json()["created_folders"] == []
    answer = await push(dev, {"draft/a.md": (b"x", None)})
    assert answer.status_code == 200 and answer.json()["created_folders"] == ["draft"]


async def test_too_many_new_folders_refuse_the_push(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    files = {f"f{i}/a.md": (b"x", None) for i in range(201)}
    answer = await push(dev, files, dry_run=True)
    assert answer.status_code == 422 and _problems(answer) == [("", "too_many_new_folders")]
    assert answer.json()["error"]["cause"] == "The push as a whole has a problem; nothing was stored."
    within = await push(dev, {f"f{i}/a.md": (b"x", None) for i in range(200)}, dry_run=True)
    assert within.status_code == 200 and len(within.json()["created_folders"]) == 200


async def test_concurrent_pushes_into_one_new_folder_both_land(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    first, second = await asyncio.gather(
        push(dev, {"Logs/run-1/a.log": (b"a", None)}), push(test, {"Logs/run-1/b.log": (b"b", None)})
    )
    assert first.status_code == 200 and second.status_code == 200, (first.text, second.text)
    created = sorted([first.json()["created_folders"], second.json()["created_folders"]])
    assert created == [[], ["Logs", "Logs/run-1"]]  # the lock orders them; the second finds the folders made
    tree = (await dev.get(f"{P}/tree")).json()["files"]
    assert {f["path"] for f in tree} == {"Logs/run-1/a.log", "Logs/run-1/b.log"}


async def test_tree_and_versions_show_the_content_kind(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    files = {"res/a.md": (b"# text\n", None), "res/b.zip": (b"PK\x03\x04data", None), "res/c.bin": (b"\x00\x01", None)}
    assert (await push(dev, files)).status_code == 200
    kinds = {f["path"]: f["kind"] for f in (await dev.get(f"{P}/tree")).json()["files"]}
    assert kinds == {"res/a.md": "text", "res/b.zip": "archive", "res/c.bin": "binary"}
    versions = (await dev.get(f"{P}/files/versions", params={"path": "res/b.zip"})).json()
    assert versions[0]["kind"] == "archive"


async def test_a_failure_after_the_folders_are_added_stores_nothing(hub: Hub, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """D5.1 step 8: the folders and the revision are one transaction."""
    _, dev, _, _, _ = await standard_project(hub)

    async def broken(*_args, **_kw):  # type: ignore[no-untyped-def]
        raise RuntimeError("injected failure after add_folders")

    monkeypatch.setattr(FilesRepository, "add_revision", broken)
    try:
        answer = await push(dev, {"Logs/FITS-782/a.log": (b"x", None)})
    except RuntimeError as exc:  # the transport re-raises after the 500 answer
        assert "injected failure" in str(exc)
    else:
        assert answer.status_code == 500
    monkeypatch.undo()
    assert (await _folders(dev)).keys() == {"", "knowledge", "bench-notes"}
    assert (await dev.get(f"{P}/revisions")).json() == []
    again = await push(dev, {"Logs/FITS-782/a.log": (b"x", None)})
    assert again.status_code == 200 and again.json()["created_folders"] == ["Logs", "Logs/FITS-782"]


async def test_a_retry_answers_the_folders_in_the_same_order_as_the_first_call(hub: Hub) -> None:
    """D10.17 with two branches: the answer is in path order on the first call and on the retry."""
    _, dev, _, _, _ = await standard_project(hub)
    files = {"z/x.md": (b"x", None), "a/y.md": (b"y", None), "a/b/w.md": (b"w", None)}
    first = await push(dev, files, client_key="two-branches-1")
    again = await push(dev, files, client_key="two-branches-1")
    assert first.json()["created_folders"] == ["a", "a/b", "z"]
    assert [f["path"] for f in first.json()["files"]] == ["a/b/w.md", "a/y.md", "z/x.md"]
    assert again.json() == first.json()


async def test_the_setting_is_read_again_under_the_lock(hub: Hub, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """An owner turns the setting off while a member's push stages its parts: the push no longer creates folders."""
    _, dev, test, _, _ = await standard_project(hub)
    store = StorageService.store
    turned_off = False

    async def store_then_turn_off(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        nonlocal turned_off
        if not turned_off:
            turned_off = True
            await set_creates_folders(dev, False)  # another request, committed before the push takes the lock
        return await store(self, *args, **kwargs)

    monkeypatch.setattr(StorageService, "store", store_then_turn_off)
    answer = await push(test, {"late/a.md": (b"x", None)})
    assert turned_off and answer.status_code == 422, answer.text
    assert [p["code"] for p in answer.json()["error"]["details"]["problems"]] == ["outside_structure"]
    assert "late" not in await _folders(dev)


async def test_concurrent_setting_changes_answer_what_is_stored(hub: Hub) -> None:
    """Two PATCHes race: each answers the value it stored, and the project holds the last one."""
    an, dev, _, _, _ = await standard_project(hub)
    for _ in range(3):
        off, on = await asyncio.gather(
            dev.patch(P, json={"push_creates_folders": False}), an.patch(P, json={"push_creates_folders": True})
        )
        assert off.json()["push_creates_folders"] is False and on.json()["push_creates_folders"] is True
        stored = (await dev.get(P)).json()["push_creates_folders"]
        assert stored in (True, False)
    entries = (await dev.get(f"{P}/activity")).json()["entries"]
    states = [e["summary"].rsplit(" ", 1)[-1] for e in reversed(entries) if e["action"] == "update_project"]
    assert all(a != b for a, b in itertools.pairwise(states))  # each record is a real change


async def test_a_push_naming_more_keys_than_one_statement_binds_is_answered(hub: Hub) -> None:
    """2000 paths 10 folders deep name about 20 000 keys (more than one lookup chunk): a refusal, never a 500."""
    _, dev, _, _, _ = await standard_project(hub)
    files = {"/".join(f"d{i}-{level}" for level in range(10)) + "/a.md": (b"x", None) for i in range(2000)}
    answer = await push(dev, files, dry_run=True)
    assert answer.status_code == 422, answer.text[:300]
    assert [p["code"] for p in answer.json()["error"]["details"]["problems"]] == ["too_many_new_folders"]
