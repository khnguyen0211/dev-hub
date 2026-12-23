"""AC-1: a user without a role in a project reads and changes nothing of it, over REST and MCP, admin or not."""

from tests.integration.conftest import Hub
from tests.integration.helpers import api_routes, publish, push, push_run, standard_project
from tests.integration.test_mcp import mcp_client

IDS = {
    "project": "sample-project",
    "folder_id": "0e3cdd0b-8a3f-4c0e-9d65-0d7f7a5d9b11",
    "user_id": "0e3cdd0b-8a3f-4c0e-9d65-0d7f7a5d9b11",
    "invitation_id": "0e3cdd0b-8a3f-4c0e-9d65-0d7f7a5d9b11",
    "version": "1.0.0",
    "number": "1",
    "name": "bench.log",
    "file_name": "bench.log",
    "path": "knowledge/a.md",
}
QUERY = {"path": "knowledge/a.md", "q": "send", "confirm": "sample-project", "from": "1", "to": "1"}
# A valid body per change, so that the answer is about access and not about the input.
BODIES: dict[tuple[str, str], object] = {
    ("POST", "/folders"): {"path": "tmp"},
    ("POST", "/folders:init"): {"folders": [{"path": "tmp"}]},
    ("PATCH", "/folders/{folder_id}"): {"description": "x"},
    ("POST", "/files:delete"): {"paths": ["knowledge/a.md"], "client_key": "k" * 10},
    ("POST", "/files:move"): {
        "moves": [{"from_path": "knowledge/a.md", "to_path": "knowledge/b.md"}],
        "client_key": "k" * 10,
    },
    ("PUT", "/users/{user_id}"): {"role": "owner"},
    ("PATCH", ""): {"push_creates_folders": False},
    ("POST", "/invitations"): {"email": "x@example.com", "role": "member"},
    ("POST", "/builds/{version}/pin"): {"pinned": True},
}


async def _filled(hub: Hub):  # type: ignore[no-untyped-def]
    an, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/a.md": (b"# A\nsend\n", None)})
    await publish(dev, "1.0.0", {"SampleSetup.msi": b"msi"})
    await push_run(test, "smoke", "1.0.0", {"bench.log": b"line\n"})
    return an, dev, test


async def test_no_role_gets_not_found_on_every_project_route(hub: Hub) -> None:
    await _filled(hub)
    chi = await hub.user("chi@example.com", "Chi Pham")
    chi_pc, _ = await hub.device(chi, "chi-pc")
    seen = 0
    for route in api_routes(hub.app):
        if not route.path.startswith("/api/v1/projects/{project}"):
            continue
        path = route.path
        for name, value in IDS.items():
            path = path.replace(f"{{{name}}}", value).replace(f"{{{name}:path}}", value)
        assert "{" not in path, path
        for method in route.methods or ():
            body = BODIES.get((method, route.path.removeprefix("/api/v1/projects/{project}")))
            # `before` names a record that exists, so that only the missing role can be the reason of the 404.
            before = {"/builds": "1.0.0", "/revisions": "2"}.get(route.path.removeprefix("/api/v1/projects/{project}"))
            answer = await chi.request(method, path, params=QUERY | ({"before": before} if before else {}), json=body)
            assert answer.status_code == 404, (method, route.path, answer.status_code, answer.text)
            assert answer.json()["error"]["code"] == "not_found", (method, route.path)
            seen += 1
    assert seen > 25  # the loop really met the project routes
    assert (await chi_pc.get("/api/v1/projects")).json() == []


async def test_uploads_are_refused_before_the_body_is_read(hub: Hub) -> None:
    await _filled(hub)
    chi_pc, _ = await hub.device(await hub.user("chi@example.com", "Chi Pham"), "chi-pc")
    for answer in (
        await push(chi_pc, {"knowledge/b.md": (b"x", None)}),
        await publish(chi_pc, "2.0.0", {"a.msi": b"x"}),
        await push_run(chi_pc, "r", None, {"a.log": b"x"}),
    ):
        assert answer.status_code == 404, answer.text


async def test_no_role_gets_not_found_on_every_mcp_tool(hub: Hub) -> None:
    await _filled(hub)
    _, token = await hub.device(await hub.user("chi@example.com", "Chi Pham"), "chi-pc")
    p = {"project": "sample-project"}
    calls = {
        "get_project": p,
        "list_files": p,
        "read_file": p | {"path": "knowledge/a.md"},
        "search": p | {"query": "send"},
        "push_files": p
        | {"message": "m", "files": [{"path": "knowledge/b.md", "content": "x"}], "client_key": "k" * 10},
        "list_builds": p,
        "list_runs": p,
        "read_run_log": p | {"run": 1, "file": "bench.log"},
        "push_run": p | {"name": "r", "status": "pass", "client_key": "k" * 10},
    }
    async with mcp_client(hub, token) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert names == set(calls) | {"list_projects"}
        for tool, args in calls.items():
            result = await client.call_tool(tool, args)
            assert result.is_error and "not_found" in str(result.content), (tool, result.content)
        # Arguments that name one record: the same answer for one that exists and one that does not (plan 009 D6).
        for tool, exists, missing in (
            ("list_builds", {"version": "1.0.0"}, {"version": "9.9.9"}),
            ("list_builds", {"before": "1.0.0"}, {"before": "9.9.9"}),
            ("list_runs", {"run": 1}, {"run": 99}),
        ):
            answers = [await client.call_tool(tool, p | extra) for extra in (exists, missing)]
            assert all(a.is_error and "not_found" in str(a.content) for a in answers), (tool, answers)
            assert answers[0].content == answers[1].content, (tool, answers)
        listed = await client.call_tool("list_projects", {})
        assert listed.structured_content == {"result": []}


async def test_the_admin_has_no_role_in_another_users_project(hub: Hub) -> None:
    an = await hub.admin()
    binh = await hub.user("binh@example.com", "Binh Le")
    assert (await binh.post("/api/v1/projects", json={"name": "bench"})).status_code == 201  # any user may create
    assert (await an.get("/api/v1/projects/bench")).status_code == 404
    assert (await an.get("/api/v1/projects")).json() == []


async def test_two_creates_of_one_name_conflict(hub: Hub) -> None:
    import asyncio

    an = await hub.admin()
    answers = await asyncio.gather(*[an.post("/api/v1/projects", json={"name": "bench"}) for _ in range(3)])
    assert sorted(a.status_code for a in answers) == [201, 409, 409]
