"""Plan 001 scenarios S1–S10 and S12 against a running dev-hub, as two users with one device each (plan 003 AC-5).

An Tran (admin, created by `create-owner`) owns `sample-project` and works on `dev-pc`; Binh Le joins it from An's
invitation link as a member and works on `test-rig-1`. Both devices sign in through the browser flow
(`oauth_client.py`); no token is in any environment variable.
"""

from __future__ import annotations

import hashlib
import subprocess
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from e2e_support.clients import PLUGIN, Cli, McpClient, WebSession, cli_has_fix, expect
from e2e_support.oauth_client import cli_login, connect_mcp

P = "/api/v1/projects/sample-project"
FLOW_V1 = "# Firmware update flow\n\nR1 Send DISPLAY_CLEAR and wait for the ack.\n"
FLOW_V2 = FLOW_V1 + "R4 Never flash while the display is on; report ClearDisplayFailed.\n"
FLOW_V3 = FLOW_V2 + "R5 Retry the ack twice.\n"
BENCH_LOG = "INFO boot\nINFO flashing 1.4.2-rc4\nERROR ClearDisplay no ack after 1800 ms\nINFO retry\nFATAL flash during display on\n"
AN, BINH = "An Tran", "Binh Le"
DEV, TEST = "dev-pc", "test-rig-1"


class World:
    """State shared by the steps: both users' web sessions, their devices' CLIs and MCP tokens."""

    def __init__(self, base: str, work: Path, admin_email: str, admin_password: str, plugin: Path = PLUGIN) -> None:
        self.base, self.work = base, work
        self.admin_email, self.admin_password = admin_email, admin_password
        self.binh_email, self.binh_password = "binh@example.com", "e2e-" + uuid.uuid4().hex
        self.an, self.binh = WebSession(base), WebSession(base)
        self.dev = Cli(base, work / DEV, work / "config" / DEV, plugin)
        self.test = Cli(base, work / TEST, work / "config" / TEST, plugin)
        self.mcp_tokens: dict[str, str] = {}
        self.commit: str | None = None  # the commit e2e.py built the image from, when it built it

    def mcp(self, device: str) -> McpClient:
        return McpClient(self.base, self.mcp_tokens[device])

    def write(self, relative: str, text: str, base: Path | None = None) -> Path:
        target = (base or self.dev.folder) / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target


def join_token(link: str, base: str) -> str:
    expect(link.startswith(base + "/join/dhi_"), f"invitation link {link}")
    return link.rsplit("/", 1)[1]


def s1_set_up(w: World) -> None:
    meta = w.an.ok("GET", "/api/v1/meta")
    expect(bool(meta["server_version"]) and meta["mcp_path"] == "/mcp", f"meta {meta}")
    if w.commit:
        expect(meta.get("commit") == w.commit, f"the server answers commit {meta.get('commit')}, built from {w.commit}")
    me = w.an.sign_in(w.admin_email, w.admin_password)
    expect(me["is_admin"] and me["device"] is None, f"admin web session {me}")
    created = w.an.ok("POST", "/api/v1/projects", {"name": "sample-project", "description": "Sample product"})
    expect(created["role"] == "owner", f"the creator is the owner {created}")
    invited = w.an.ok("POST", f"{P}/invitations", {"email": w.binh_email, "role": "member"})
    token = join_token(invited["link"], w.base)
    preview = w.binh.ok("GET", f"/api/v1/join/{token}")
    expect(preview["state"] == "open" and not preview["has_user"] and preview["role"] == "member", f"{preview}")
    joined = w.binh.ok("POST", f"/api/v1/join/{token}", {"display_name": BINH, "password": w.binh_password})
    expect(joined["name"] == BINH and not joined["is_admin"], f"joined {joined}")
    code, _, said = w.dev.run("login", w.base, "--no-browser", "--device=Dev_PC", ok=False)  # I23: refused at once
    expect(code == 2 and "lowercase letters" in said and "Open:" not in said, f"login --device=Dev_PC → {code} {said}")
    for cli, web, device, name, email in ((w.dev, w.an, DEV, AN, w.admin_email),
                                          (w.test, w.binh, TEST, BINH, w.binh_email)):
        answer = cli_login(cli, web, device)
        expect(answer == {"server": w.base, "name": name, "email": email, "device": device}, f"login {answer}")
        _, who, _ = cli.run("whoami")
        expect(who["device"] == device, f"whoami {who}")
        w.mcp_tokens[device] = connect_mcp(w.base, web, device)
    users = {u["name"]: u["role"] for u in w.an.ok("GET", f"{P}/users")}
    expect(users == {AN: "owner", BINH: "member"}, f"users of the project {users}")


def s2_init_from_folder(w: World) -> None:
    w.write("knowledge/firmware-update-flow.md", FLOW_V1)
    w.write("knowledge/log-format.md", "# Log format\nLevels: INFO, ERROR, FATAL.\n")
    w.write("specs/display.md", "# Display spec\n")
    w.write(".env", "API_TOKEN=not-a-real-secret\n")
    w.write(".gitignore", "*.tmp\n")
    w.write("scratch.tmp", "ignored by git\n")
    subprocess.run(["git", "init", "-q"], cwd=w.dev.folder, check=True)
    _, plan, _ = w.dev.run("init", "sample-project", "--from", ".")
    expect(plan["folders"] == ["knowledge", "specs"], f"planned folders {plan['folders']}")
    expect(".env" in plan["skipped_secrets"] and "scratch.tmp" not in plan["files"], f"plan filters {plan}")
    _, done, _ = w.dev.run("init", "sample-project", "--from", ".", "--yes")
    expect(done["revision"] == 1, f"init revision {done}")
    tree = w.an.ok("GET", f"{P}/tree")
    paths = sorted(f["path"] for f in tree["files"])
    expect(paths == [".gitignore", "knowledge/firmware-update-flow.md", "knowledge/log-format.md",
                     "specs/display.md"], f"tree after init {paths}")


def s3_structure_on_the_web(w: World) -> None:
    w.an.ok("POST", f"{P}/folders", {"path": "bench-notes", "description": "Notes from bench tests",
                                         "allowed_extensions": [".md", ".txt"], "is_open": True})
    knowledge = next(f for f in w.an.ok("GET", f"{P}/folders") if f["path"] == "knowledge")
    w.an.ok("PATCH", f"{P}/folders/{knowledge['id']}", {"description": "How the product works",
                                                           "allowed_extensions": [".md"]})


def s4_push_files(w: World) -> None:
    w.write("knowledge/firmware-update-flow.md", FLOW_V2)
    _, dry, _ = w.dev.run("push", "knowledge", "--dry-run")
    expect(dry["dry_run"] and [f["path"] for f in dry["files"]] == ["knowledge/firmware-update-flow.md"], f"{dry}")
    _, done, _ = w.dev.run("push", "knowledge", "-m", "R4 added")
    expect(done["revision"] == 2 and done["files"] == [
        {"path": "knowledge/firmware-update-flow.md", "action": "update", "version": 2}], f"push r2 {done}")
    _, again, _ = w.dev.run("push", "knowledge")
    expect(again["revision"] is None, "nothing changed → no revision")


def s5_publish_build(w: World) -> None:
    msi = w.write("out/SampleSetup.msi", "MZ fake installer\n" * 500)
    _, build, _ = w.dev.run("publish-build", "1.4.2-rc4", str(msi), "--commit", "9f2c1ab", "--notes", "rc4")
    expect(build["revision"] == 2, f"build revision {build['revision']}")
    expect(build["files"][0]["sha256"] == hashlib.sha256(msi.read_bytes()).hexdigest(), "build sha")


def s6_pull_build(w: World) -> None:
    _, pulled, _ = w.test.run("pull-build", "--project", "sample-project")
    got = Path(pulled["folder"]) / "SampleSetup.msi"
    expect(got.read_bytes() == (w.dev.folder / "out/SampleSetup.msi").read_bytes(), "pulled build equals")


def s7_push_run(w: World) -> None:
    w.write("logs/bench.log", BENCH_LOG, w.test.folder)
    _, run, _ = w.test.run("push-run", "rc4-bench-run", "logs/bench.log", "--project", "sample-project", "--build",
                           "1.4.2-rc4", "--status", "fail", "--env", "device=W30")
    expect(run["number"] == 1 and run["error_count"] == 2 and run["build"] == "1.4.2-rc4", f"run {run}")


def s8_explain_with_the_right_files(w: World) -> None:
    w.write("knowledge/firmware-update-flow.md", FLOW_V3)
    w.dev.run("push", "knowledge", "-m", "R5")  # r3, after the build
    mcp = w.mcp(TEST)
    expect(len(mcp.tools()) == 10, "10 MCP tools")
    old = mcp.call("read_file", project="sample-project", path="knowledge/firmware-update-flow.md",
                   build="1.4.2-rc4")
    expect((old.get("revision"), old.get("version")) == (2, 2), f"read at build {old}")
    expect("R4 Never flash" in old["content"] and "R5" not in old["content"], "content as of the build")
    expect(old["content"].startswith("<devhub-content"), "wrapped")
    hits = mcp.call("search", project="sample-project", query="flash display", build="1.4.2-rc4")
    expect({(h["path"], h["version"]) for h in hits["hits"]} == {("knowledge/firmware-update-flow.md", 2)}, f"search {hits}")


def s9_find_the_cause(w: World) -> None:
    mcp = w.mcp(DEV)
    runs = mcp.call("list_runs", project="sample-project", has_errors=True)
    expect(runs["runs"][0]["number"] == 1 and runs["runs"][0]["error_count"] == 2, f"runs {runs}")
    log = mcp.call("read_run_log", project="sample-project", run=1, file="bench.log", grep="ERROR")
    expect(log["matches"] == 1 and "    3 | ERROR ClearDisplay" in log["content"], f"grep {log}")


def s10_refusals(w: World) -> None:
    w.test.run("bind", "sample-project")
    # With "Pushes create folders" off, a new folder is refused for a push and for a member's mkdir (plan 005 D5.1).
    off = w.an.ok("PATCH", P, {"push_creates_folders": False})
    expect(off["push_creates_folders"] is False, f"setting off: {off}")
    w.write("results/bench.xlsx", "x", w.test.folder)
    w.write("knowledge/run.log", "x", w.test.folder)
    code, data, err = w.test.run("push", "results", "knowledge", ok=False)
    expect(code == 1 and "results/bench.xlsx" in err and "knowledge/run.log" in err, f"refused whole: {err}")
    cli_has_fix(data, "push outside the structure")
    expect(all(p.get("fix") for p in data["problems"]), f"every problem has its fix: {data['problems']}")
    (w.test.folder / "results/bench.xlsx").unlink()
    (w.test.folder / "knowledge/run.log").unlink()
    w.test.run("pull", "knowledge", "--revision", "1")  # version 1 of the flow
    w.write("knowledge/firmware-update-flow.md", FLOW_V1 + "test-rig-1 edit\n", w.test.folder)
    code, data, err = w.test.run("push", "knowledge", ok=False)
    expect(code == 1 and "stale" in err.lower(), f"stale refused: {err}")
    cli_has_fix(data, "stale push")
    code, data, err = w.test.run("mkdir", "tmp", ok=False)
    expect(code == 1 and "folder_creation_not_allowed" in err, f"member cannot add a folder: {err}")
    cli_has_fix(data, "a member's mkdir with the setting off")
    w.an.ok("PATCH", P, {"push_creates_folders": True})  # back on: members create folders again
    w.test.run("mkdir", "bench-notes/wheel-w30", "--description", "W30 wheel")
    refused = w.an.ok("GET", f"{P}/activity?refused=true")
    expect(len(refused["entries"]) >= 3, f"refusals in activity: {refused}")


def s12_agent_writes_a_note(w: World) -> None:
    mcp = w.mcp(TEST)
    note = {"path": "bench-notes/wheel-w30/ack-timing.md", "content": "# Ack timing\n1.8 s on W30\n"}
    key = uuid.uuid4().hex
    plan = mcp.call("push_files", project="sample-project", files=[note], message="ack timing", client_key=key)
    expect(plan.get("dry_run") is True and plan["files"][0]["action"] == "add", f"dry run {plan}")
    done = mcp.call("push_files", project="sample-project", files=[note], message="ack timing", client_key=key,
                    dry_run=False)
    expect(done.get("revision") == 4, f"note revision {done}")


SCENARIOS: list[tuple[str, Callable[[World], Any]]] = [
    ("S1 set up", s1_set_up), ("S2 init from a folder", s2_init_from_folder),
    ("S3 structure on the web", s3_structure_on_the_web), ("S4 push files", s4_push_files),
    ("S5 publish a build", s5_publish_build), ("S6 pull a build", s6_pull_build), ("S7 push a run", s7_push_run),
    ("S8 explain with the right files", s8_explain_with_the_right_files), ("S9 find the cause", s9_find_the_cause),
    ("S10 refusals", s10_refusals), ("S12 agent writes a note", s12_agent_writes_a_note),
]
