"""Every REST error states its cause and its fix (ADR 0014, plan 005 D4.1): application errors, push refusals with
problems, route errors, body validation, upload validation and server faults share one envelope."""

import json
import uuid

import httpx
import pytest

from app.modules.devices.service import DevicesService
from tests.integration.conftest import Hub
from tests.integration.helpers import P, manifest_parts, push, standard_project

KEYS = {"code", "message", "cause", "fix", "details"}


def _error(response: httpx.Response) -> dict:  # type: ignore[type-arg]
    error = response.json()["error"]
    assert set(error) == KEYS, error
    assert error["cause"] and error["fix"], error
    assert error["message"] == f"{error['cause']} {error['fix']}"  # clients older than 0.3.0 read `message`
    for problem in error["details"].get("problems", []):
        assert {"path", "code", "message", "fix"} <= set(problem) and problem["message"] and problem["fix"], problem
    return error  # type: ignore[no-any-return]


async def test_push_refusal_lists_every_problem_with_its_fix(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    settings = await dev.patch(P, json={"push_creates_folders": False})
    assert settings.status_code == 200 and settings.json()["push_creates_folders"] is False
    files = {
        "tmp/x.md": (b"x", None),
        "knowledge/r.log": (b"x", None),
        "knowledge/a.md": (b"x", None),
        "Knowledge/b.md": (b"x", None),
    }
    parts = manifest_parts(files)
    manifest = json.loads(parts["manifest"][1])
    manifest["files"].append(dict(manifest["files"][2]))  # knowledge/a.md listed twice
    parts["manifest"] = (None, json.dumps(manifest))
    answer = await dev.post(f"{P}/pushes", files=parts)
    assert answer.status_code == 422, answer.text
    error = _error(answer)
    assert error["code"] == "push_refused" and error["cause"] == "4 of 5 paths have a problem; nothing was stored."
    problems = {p["path"]: p for p in error["details"]["problems"]}
    assert [p["code"] for p in error["details"]["problems"]] == [
        "outside_structure",
        "type_not_allowed",
        "name_case_clash",
        "listed_twice",
    ]
    assert problems["Knowledge/b.md"]["fix"] == "Use knowledge/b.md."
    assert problems["tmp/x.md"]["message"].startswith("Folder tmp/ does not exist")
    assert "devhub mkdir tmp" in problems["tmp/x.md"]["fix"]
    assert problems["knowledge/r.log"]["message"] == "Folder knowledge/ takes only .md; knowledge/r.log is .log."
    assert "allow .log in knowledge/" in problems["knowledge/r.log"]["fix"]
    assert "where" not in problems["tmp/x.md"]  # `where` belongs to validation problems only


async def test_stale_push_is_a_conflict_with_the_version_to_merge(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    assert (await push(dev, {"knowledge/a.md": (b"one", None)})).status_code == 200
    answer = await push(dev, {"knowledge/a.md": (b"two", None)})
    error = _error(answer)
    assert answer.status_code == 409 and error["code"] == "conflict"
    (problem,) = error["details"]["problems"]
    assert problem == {
        "path": "knowledge/a.md",
        "code": "stale_base",
        "message": "knowledge/a.md: the file already exists at version 1.",
        "fix": "Pull it, merge, and push with base_version 1.",
    }


async def test_missing_part_names_the_part(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    answer = await dev.post(f"{P}/pushes", files=manifest_parts({"knowledge/a.md": (b"x", None)}, send=set()))
    error = _error(answer)
    assert answer.status_code == 422 and error["details"]["problems"][0]["code"] == "missing_part"
    assert error["cause"] == "No content was sent for knowledge/a.md (multipart part file0)."


async def test_application_errors_carry_cause_fix_and_details(hub: Hub) -> None:
    an, dev, test, _, _ = await standard_project(hub)
    unknown = _error(await dev.get("/api/v1/projects/nope"))
    assert unknown["code"] == "not_found" and unknown["details"]["problems"][0]["code"] == "project_not_visible"
    assert "list_projects" in unknown["fix"]
    owner_only = await test.delete(f"{P}/folders/{uuid.uuid4()}")
    error = _error(owner_only)
    assert owner_only.status_code == 403 and error["details"]["problems"][0]["code"] == "needs_owner"
    assert error["cause"].startswith("Binh Le is member of sample-project")
    web_only = _error(await dev.post(f"{P}/invitations", json={"email": "x@example.com", "role": "member"}))
    assert web_only["details"] == {"reason": "web_session_required"} and "browser" in web_only["fix"]
    signed_out = await hub.client().get("/api/v1/projects")
    assert signed_out.status_code == 401 and _error(signed_out)["code"] == "unauthenticated"
    bad_token = await hub.client("not-a-token").get("/api/v1/projects")
    assert "devhub login" in _error(bad_token)["fix"]
    assert (await an.get("/api/v1/projects")).status_code == 200


async def test_route_errors_have_cause_and_fix(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    unknown = await dev.get("/api/v1/no-such-thing")
    assert unknown.status_code == 404 and _error(unknown)["code"] == "not_found"
    # Every method under /api reaches the catch-all route, so a wrong method is a not_found with the same fix.
    wrong_method = await dev.put("/api/v1/projects")
    error = _error(wrong_method)
    assert wrong_method.status_code == 404 and error["cause"] == "There is no API endpoint /api/v1/projects."
    assert error["fix"] == "Check the path against /api/docs."


async def test_body_validation_problems_keep_where_next_to_path(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    answer = await dev.post("/api/v1/projects", json={"description": 5})
    error = _error(answer)
    assert answer.status_code == 422 and error["code"] == "invalid_input"
    paths = [p["path"] for p in error["details"]["problems"]]
    assert "body.name" in paths
    for problem in error["details"]["problems"]:
        assert problem["where"] == problem["path"] and problem["code"] == "invalid_field"


async def test_upload_json_validation_problems_keep_where(hub: Hub) -> None:
    _, dev, _, _, _ = await standard_project(hub)
    answer = await dev.post(f"{P}/pushes", files={"manifest": (None, json.dumps({"files": "x"}))})
    error = _error(answer)
    assert answer.status_code == 422 and error["cause"].endswith(
        "of the manifest JSON are not valid; nothing was taken."
    )
    wheres = {p["where"] for p in error["details"]["problems"]}
    assert {"client_key", "files"} <= wheres
    missing = _error(await dev.post(f"{P}/pushes", files={"other": (None, "{}")}))
    assert missing["cause"] == "The multipart field 'manifest' (JSON) is missing."


async def test_server_fault_names_the_request_id(hub: Hub, monkeypatch: pytest.MonkeyPatch) -> None:
    an = await hub.admin()
    plain = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=hub.app, raise_app_exceptions=False),
        base_url="http://localhost",
        cookies=an.cookies,
    )

    async def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("a bug at /srv/secret/path")

    monkeypatch.setattr(DevicesService, "list_mine", broken)
    answer = await plain.get("/api/v1/me/devices")
    error = _error(answer)
    assert answer.status_code == 500 and error["code"] == "internal" and "secret" not in answer.text
    assert error["fix"].startswith("Retry once; if it fails again, give the admin the request id ")
    request_id = error["fix"].removeprefix("Retry once; if it fails again, give the admin the request id ").rstrip(".")
    assert len(request_id) >= 8 and request_id.isalnum()
