"""S2, S4, S10: pushes as whole-or-nothing revisions, versions, reads at a revision, search, deletion."""

import hashlib

from app.config import Settings
from app.main import build_context, create_app
from tests.integration.conftest import Hub
from tests.integration.helpers import P, push, set_creates_folders, standard_project
from tests.integration.migration_support import sql

FLOW_V1 = b"# Firmware update flow\n\nR1 Send DISPLAY_CLEAR and wait for the ack.\n"
FLOW_V2 = FLOW_V1 + b"R4 Never flash while the display is on; report ClearDisplayFailed.\n"


async def test_push_creates_revisions_and_versions(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    first = await push(dev, {"knowledge/flow.md": (FLOW_V1, None), "knowledge/glossary.md": (b"# Glossary\n", None)})
    assert first.status_code == 200, first.text
    assert first.json()["revision"] == 1
    assert {f["action"] for f in first.json()["files"]} == {"add"}
    second = await push(dev, {"knowledge/flow.md": (FLOW_V2, 1), "knowledge/glossary.md": (b"# Glossary\n", 1)})
    body = second.json()
    assert body["revision"] == 2
    assert {f["path"]: f["action"] for f in body["files"]} == {
        "knowledge/flow.md": "update",
        "knowledge/glossary.md": "unchanged",
    }
    versions = (await dev.get(f"{P}/files/versions", params={"path": "knowledge/flow.md"})).json()
    assert [(v["version"], v["revision"], v["pushed_by"]) for v in versions] == [
        (2, 2, "An Tran @ dev-pc"),
        (1, 1, "An Tran @ dev-pc"),
    ]


async def test_push_with_nothing_changed_makes_no_revision(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (FLOW_V1, None)})
    again = await push(dev, {"knowledge/flow.md": (FLOW_V1, 1)})
    assert again.json()["revision"] == 1
    assert len((await dev.get(f"{P}/revisions")).json()) == 1


async def test_push_refused_as_a_whole_lists_every_problem(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await set_creates_folders(dev, False)  # results/ is then outside the structure
    response = await push(
        test,
        {
            "results/bench.xlsx": (b"x", None),
            "knowledge/run.log": (b"log", None),
            "knowledge/ok.md": (b"# fine\n", None),
        },
    )
    assert response.status_code == 422
    problems = {p["path"]: p["code"] for p in response.json()["error"]["details"]["problems"]}
    assert problems == {"results/bench.xlsx": "outside_structure", "knowledge/run.log": "type_not_allowed"}
    assert (await dev.get(f"{P}/tree")).json()["files"] == []
    refused = (await dev.get(f"{P}/activity", params={"refused": True})).json()["entries"]
    assert refused[0]["action"] == "push_files" and refused[0]["outcome"] == "refused"


async def test_stale_push_is_refused_with_conflict(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (FLOW_V1, None)})
    await push(dev, {"knowledge/flow.md": (FLOW_V2, 1)})
    stale = await push(test, {"knowledge/flow.md": (b"# my edit\n", 1)})
    assert stale.status_code == 409
    assert stale.json()["error"]["details"]["problems"][0]["code"] == "stale_base"
    new_over_existing = await push(test, {"knowledge/flow.md": (b"# mine\n", None)})
    assert new_over_existing.status_code == 409


async def test_retry_with_same_client_key_returns_first_result(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    first = await push(dev, {"knowledge/flow.md": (FLOW_V1, None)}, client_key="retry-key-0001")
    again = await push(dev, {"knowledge/flow.md": (FLOW_V1, None)}, client_key="retry-key-0001")
    assert again.status_code == 200 and again.json() == first.json()


async def test_dry_run_stores_nothing(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    plan = await push(dev, {"knowledge/flow.md": (FLOW_V1, None)}, dry_run=True)
    assert plan.json() == {
        "revision": None,
        "dry_run": True,
        "files": [{"path": "knowledge/flow.md", "action": "add", "version": 1}],
        "created_folders": [],
    }
    assert (await dev.get(f"{P}/tree")).json()["revision"] == 0


async def test_content_must_match_manifest(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    missing = await push(dev, {"knowledge/flow.md": (FLOW_V1, None)}, send=set())
    assert missing.status_code == 422
    assert missing.json()["error"]["details"]["problems"][0]["code"] == "missing_part"


async def test_tree_lines_and_search_at_a_revision(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (FLOW_V1, None)})
    await push(dev, {"knowledge/flow.md": (FLOW_V2, 1), "knowledge/new.md": (b"# New\n", None)})
    old = (await test.get(f"{P}/tree", params={"revision": 1})).json()
    assert [(f["path"], f["version"]) for f in old["files"]] == [("knowledge/flow.md", 1)]
    lines = (await test.get(f"{P}/files/lines", params={"path": "knowledge/flow.md", "revision": 1})).json()
    assert lines["total_lines"] == 3 and lines["lines"][2]["text"].startswith("R1")
    found = (await test.get(f"{P}/search", params={"q": "ClearDisplayFailed"})).json()
    assert found["hits"][0]["path"] == "knowledge/flow.md" and found["hits"][0]["line"] == 4
    assert (await test.get(f"{P}/search", params={"q": "ClearDisplayFailed", "revision": 1})).json()["hits"] == []


async def test_owner_deletes_file_as_new_revision(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (FLOW_V1, None)})
    deleted = await dev.post(f"{P}/files:delete", json={"paths": ["knowledge/flow.md"], "client_key": "delete-0001"})
    assert deleted.status_code == 200 and deleted.json()["revision"] == 2
    assert (await dev.get(f"{P}/tree")).json()["files"] == []
    assert len((await dev.get(f"{P}/tree", params={"revision": 1})).json()["files"]) == 1
    raw = await dev.get(f"{P}/files/raw", params={"path": "knowledge/flow.md", "revision": 1})
    assert raw.content == FLOW_V1 and raw.headers["content-disposition"].startswith("attachment")


async def test_every_line_of_a_file_with_unusual_ends_is_reached(hub: Hub) -> None:
    """FR-5: the total, the slices and the search count lines the same way, also for rows stored with another total."""
    _, dev, _, _, _ = await standard_project(hub)
    content = "one\ftwo\nthree\u2028still three\r\nfour\rfive needle\n".encode()
    assert (await push(dev, {"bench-notes/ends.txt": (content, None)})).status_code == 200
    for stored in (None, 9, 1):  # as pushed now, and as older code may have counted
        if stored is not None:
            await sql(f"update file_versions set line_count = {stored}")  # noqa: S608
        seen, at = [], 1
        while at is not None:
            page = (
                await dev.get(f"{P}/files/lines", params={"path": "bench-notes/ends.txt", "from": at, "limit": 1})
            ).json()
            assert page["total_lines"] == 4
            seen += [line["text"] for line in page["lines"]]
            at = page["next_from_line"]
        assert seen == ["one\ftwo", "three\u2028still three", "four", "five needle"]
    hits = (await dev.get(f"{P}/search", params={"q": "needle"})).json()["hits"]
    assert [h["line"] for h in hits] == [4]


async def test_a_search_answers_the_lines_with_the_words(hub: Hub) -> None:
    """FR-7: a phrase, and the best lines first; before, any line with a part of any word was answered."""
    _, dev, _, _, _ = await standard_project(hub)
    text = b"package one\npackage two\npackage three\nthe ack of clear display\nclear all\n"
    assert (await push(dev, {"bench-notes/s.txt": (text, None)})).status_code == 200

    async def lines(query: str) -> list[int]:
        return [h["line"] for h in (await dev.get(f"{P}/search", params={"q": query})).json()["hits"]]

    assert await lines("ack") == [4]
    assert await lines('"clear display"') == [4]
    assert await lines("clear -missing") == [4, 5]


async def test_a_text_with_many_words_is_stored_and_found(settings: Settings) -> None:
    """FR-1: 58,000 different words are more than one tsvector holds; the push must not fail for the search's sake."""
    app = create_app(build_context(settings.model_copy(update={"text_max_bytes": 2**21, "max_file_bytes": 2**22})))
    try:
        _, dev, _, _, _ = await standard_project(Hub(app))
        words = [hashlib.md5(str(n).encode()).hexdigest() for n in range(58_000)]  # noqa: S324  (not a secret)
        pushed = await push(dev, {"bench-notes/words.txt": ("\n".join(words).encode(), None)})
        assert pushed.status_code == 200, pushed.text
        hits = (await dev.get(f"{P}/search", params={"q": words[0]})).json()["hits"]
        assert [(h["path"], h["line"]) for h in hits] == [("bench-notes/words.txt", 1)]
        end = await dev.get(f"{P}/files/lines", params={"path": "bench-notes/words.txt", "from": 58_000})
        assert end.json()["lines"] == [{"n": 58_000, "text": words[-1]}]
    finally:
        await app.state.ctx.db.dispose()
