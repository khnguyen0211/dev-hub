"""Review fixes: idempotent retries racing on the lock, upload limits while streaming, the JSON error shape."""

import asyncio
import hashlib
import json
import uuid

from tests.integration.conftest import Hub
from tests.integration.helpers import P, manifest_parts, publish, standard_project


async def test_parallel_push_retries_with_one_key_return_the_first_result(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    key = uuid.uuid4().hex
    parts = manifest_parts({"knowledge/flow.md": (b"# Flow\n", None)}, client_key=key)
    answers = await asyncio.gather(*[dev.post(f"{P}/pushes", files=parts) for _ in range(4)])
    assert [a.status_code for a in answers] == [200] * 4, [a.text for a in answers]
    assert {a.json()["revision"] for a in answers} == {1}
    assert len((await dev.get(f"{P}/revisions")).json()) == 1


async def test_parallel_run_retries_with_one_key_store_one_run(hub: Hub) -> None:
    _, _, test, _, _ = await standard_project(hub)
    meta = {"name": "bench", "client_key": uuid.uuid4().hex, "status": "fail"}
    parts = {"meta": (None, json.dumps(meta)), "file0": ("bench.log", b"ERROR a\nINFO b\n")}
    answers = await asyncio.gather(*[test.post(f"{P}/runs", files=parts) for _ in range(4)])
    assert [a.status_code for a in answers] == [201] * 4, [a.text for a in answers]
    assert {a.json()["number"] for a in answers} == {1}
    run = answers[0].json()
    assert run["files"][0]["sha256"] == hashlib.sha256(b"ERROR a\nINFO b\n").hexdigest()


async def test_parallel_build_retries_with_one_key_return_the_build(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    key = uuid.uuid4().hex
    answers = await asyncio.gather(*[publish(dev, "1.0.0", {"a.msi": b"MZ"}, key=key) for _ in range(3)])
    assert [a.status_code for a in answers] == [201] * 3, [a.text for a in answers]


async def test_file_part_over_limit_is_refused_while_streaming(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    big = b"x" * (1024 * 1024 + 1)  # the test settings allow 1 MB per project file
    response = await dev.post(f"{P}/pushes", files=manifest_parts({"knowledge/big.md": (big, None)}))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "too_large"


async def test_upload_from_non_member_is_refused_before_the_body_is_read(hub: Hub) -> None:
    await standard_project(hub)
    stranger, _ = await hub.device(await hub.user("chi@example.com", "Chi Pham"), "chi-pc")
    response = await stranger.post(f"{P}/pushes", files=manifest_parts({"knowledge/a.md": (b"x", None)}))
    assert response.status_code == 404


async def test_broken_multipart_and_unknown_path_answer_the_json_error(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    broken = await dev.post(
        f"{P}/pushes", content=b"--x\r\nnot a part", headers={"Content-Type": "multipart/form-data; boundary=x"}
    )
    assert broken.status_code == 422 and broken.json()["error"]["code"] == "invalid_input"
    unknown = await dev.get("/api/v1/no-such-thing")
    assert unknown.status_code == 404 and unknown.json()["error"]["code"] == "not_found"


async def test_parallel_builds_of_one_version_with_different_keys_store_one(hub: Hub) -> None:
    """ADR 0007: the unique-version race ends in one build and 409s, never a 500 (write_or_conflict)."""
    _, dev, _, _, _ = await standard_project(hub)
    answers = await asyncio.gather(*[publish(dev, "2.0.0", {"a.msi": b"MZ"}, key=uuid.uuid4().hex) for _ in range(4)])
    codes = sorted(a.status_code for a in answers)
    assert codes == [201, 409, 409, 409], [a.text for a in answers]
    assert all(a.json()["error"]["code"] == "conflict" for a in answers if a.status_code == 409)
    builds = (await dev.get(f"{P}/builds")).json()
    assert [b["version"] for b in builds] == ["2.0.0"]


async def test_folder_with_file_history_is_not_removed(hub: Hub) -> None:
    """ADR 0007: the foreign key from file versions turns the delete into a 409 (commit_or_conflict)."""
    _, dev, _, _, _ = await standard_project(hub)
    pushed = await dev.post(f"{P}/pushes", files=manifest_parts({"knowledge/a.md": (b"# A", None)}))
    assert pushed.status_code == 200, pushed.text
    deleted = await dev.post(f"{P}/files:delete", json={"paths": ["knowledge/a.md"], "client_key": uuid.uuid4().hex})
    assert deleted.status_code == 200, deleted.text
    knowledge = next(f for f in (await dev.get(f"{P}/folders")).json() if f["path"] == "knowledge")
    refused = await dev.delete(f"{P}/folders/{knowledge['id']}")
    assert refused.status_code == 409 and "file history" in refused.json()["error"]["message"]
    assert any(f["path"] == "knowledge" for f in (await dev.get(f"{P}/folders")).json())
