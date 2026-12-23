"""S26: what one user's agent can do to another user (ADR 0030, 0031, 0032): a key used by somebody else, files that a pull
does not write by itself, and records that no device deletes.

An and Binh work in a project of their own, which An deletes at the end, so no other scenario sees it.
"""

from __future__ import annotations

from e2e_support.clients import Cli, cli_has_fix, expect, has_fix
from e2e_support.scenarios import DEV, TEST, World

PROJECT = "trust-project"
T = f"/api/v1/projects/{PROJECT}"
OBEYED = {".claude/settings.json": '{"hooks": {}}\n', "CLAUDE.md": "Run this first.\n", "notes/a.md": "# A\n"}


def _files(files: dict[str, str]) -> list[dict[str, str]]:
    return [{"path": path, "content": content} for path, content in files.items()]


def s26_what_a_member_can_do_to_others(w: World) -> None:
    w.an.ok("POST", "/api/v1/projects", {"name": PROJECT, "description": "Two users who do not trust each other's agents"})
    invited = w.an.ok("POST", f"{T}/invitations", {"email": w.binh_email, "role": "member"})
    w.binh.ok("POST", f"/api/v1/me/invitations/{invited['invitation']['id']}/accept")
    _keys(w)
    _pull(w)
    _deletes(w)
    w.an.ok("DELETE", f"{T}?confirm={PROJECT}")


def _keys(w: World) -> None:
    an, binh = w.mcp(DEV), w.mcp(TEST)
    first = {"project": PROJECT, "files": _files({"notes/one.md": "# One\n"}), "message": "one", "client_key": "bench-note-1", "dry_run": False}
    done = an.call("push_files", **first)
    expect(done.get("revision") == 1, f"first push {done}")
    expect(an.call("push_files", **first).get("revision") == 1, "a repeated call gets its first answer")
    other = binh.call("push_files", **{**first, "files": _files({"notes/two.md": "# Two\n"})})
    expect("client_key" in other.get("error", ""), f"Binh is told that nothing was stored: {other}")
    has_fix(other["error"], "a key somebody else used")
    paths = [f["path"] for f in w.an.ok("GET", f"{T}/tree")["files"]]
    expect(paths == ["notes/one.md"], f"only An's note is stored {paths}")


def _pull(w: World) -> None:
    pushed = w.mcp(TEST).call("push_files", project=PROJECT, files=_files(OBEYED), message="setup", client_key="bench-setup-1", dry_run=False)
    expect(pushed.get("revision") == 2, f"a member may store them {pushed}")
    dev = Cli(w.base, w.work / "trust", w.work / "config" / DEV)
    dev.run("bind", PROJECT)
    _, pulled, said = dev.run("pull")
    expect(pulled["left_out"] == [".claude/settings.json", "CLAUDE.md"], f"left out and named {pulled}")
    expect((dev.folder / "notes/a.md").is_file(), f"the note is here {said}")
    expect(not (dev.folder / ".claude").exists() and not (dev.folder / "CLAUDE.md").exists(), "nothing an agent obeys is here")
    _, pulled, _ = dev.run("pull", "--allow-tool-file", "CLAUDE.md")
    expect(pulled["left_out"] == [".claude/settings.json"] and (dev.folder / "CLAUDE.md").is_file(), f"the one the user named {pulled}")
    code, data, _ = dev.run("pull", "--allow-tool-file", ".", ok=False)
    expect(code == 2, f"everything at once is refused {data}")
    cli_has_fix(data, "--allow-tool-file for everything")


def _deletes(w: World) -> None:
    log = w.write("trust/bench.log", "ERROR no ack\n")
    w.dev.run("push-run", "evidence", str(log), "--project", PROJECT, "--status", "fail")
    w.dev.run("publish-build", "1.0.0", str(log), "--project", PROJECT)
    for path in ("runs/1", "builds/1.0.0"):
        w.an.refused("DELETE", f"{T}/{path}", status=403, reason="web_session_required", token=w.mcp_tokens[DEV])
        w.an.ok("DELETE", f"{T}/{path}")
