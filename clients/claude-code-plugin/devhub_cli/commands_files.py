"""Project file commands: bind, status, init, push, mkdir; pull is in `command_pull.py` (requirements FR-14, tech design D5.2, D5.6)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from devhub_cli.config import Binding, CliError, find_binding, require_binding, write_binding
from devhub_cli.http import ApiError, Client, Upload, segment
from devhub_cli.listing import LocalFile, folders_of, list_files
from devhub_cli.output import Out
from devhub_cli.push_plan import left_server, outdated_note, plan_local, removed_note, server_spelling
from devhub_cli.remote_tree import relative_to_root, remote_tree
from devhub_cli.tool_files import is_tool_file


def cmd_bind(client: Client, out: Out, project: str, folder: str) -> int:
    root = Path(folder).resolve()
    info = client.get(f"/api/v1/projects/{segment(project)}")
    write_binding(root, project)
    out.done(f"Bound {root} to project {project} (your role: {info['role']}).", {"root": str(root), **info})
    return 0


def cmd_status(client: Client, out: Out, cwd: Path) -> int:
    meta = client.get("/api/v1/meta")
    me = client.get("/api/v1/me")
    commit = meta.get("commit")  # which code runs; a server older than 0.3.0 does not say (plan 005 FR-16)
    data: dict[str, Any] = {"server": client.url, "server_version": meta["server_version"], "server_commit": commit,
                            "me": me}
    build = f"version {meta['server_version']}" + (f", commit {commit}" if commit else "")
    lines = [f"Server {client.url} ({build}) as {me['name']} @ {me['device']['name']}."]
    binding = find_binding(cwd)
    if binding is None:
        lines.append("This folder is not bound to a project (`devhub bind <project>`).")
    else:
        revision, remote = remote_tree(client, binding.project)
        local = server_spelling(binding, list_files(binding.root).files, remote)
        changes = plan_local(binding, local, remote, left_server(client, binding, [f.path for f in local], remote))
        data.update(project=binding.project, root=str(binding.root), revision=revision, changes=changes["summary"])
        lines.append(f"Folder {binding.root} → project {binding.project}, newest revision r{revision}.")
        lines.append("Local changes: " + (", ".join(f"{v} {k}" for k, v in changes["summary"].items() if v)
                                          or "none") + ".")
        for item in changes["items"][:20]:
            lines.append(f"  {item['action']:<9} {item['path']}")
    out.done("\n".join(lines), data)
    return 0


def push_files(client: Client, out: Out, binding: Binding, local: list[LocalFile], message: str, dry_run: bool,
               client_key: str | None = None, restore: bool = False) -> dict[str, Any] | None:
    _, remote = remote_tree(client, binding.project)
    local = server_spelling(binding, local, remote)
    gone = set() if restore else left_server(client, binding, [f.path for f in local], remote)
    plan = plan_local(binding, local, remote, gone)
    removed = [i["path"] for i in plan["items"] if i["action"] == "removed"]
    if removed:
        out.note(removed_note(removed))
    outdated = [i["path"] for i in plan["items"] if i["action"] == "outdated"]
    if outdated:
        out.note(outdated_note(outdated))
    named = {"removed_on_server": removed, "left_out": outdated}
    changed = [i for i in plan["items"] if i["action"] not in ("unchanged", "removed", "outdated")]
    if not changed:
        same = "no other file changed" if removed or outdated else "every file equals the newest revision"
        out.done(f"Nothing to push: {same}.", {"revision": None, "files": [], **named})
        return None
    manifest = {
        "client_key": client_key or "cli-" + uuid.uuid4().hex,
        "message": message,
        "dry_run": dry_run,
        "files": [{"path": i["path"], "sha256": i["file"].sha256, "size": i["file"].size,
                   "base_version": i["base_version"]} for i in changed],
    }
    uploads = [] if dry_run else [Upload(f"file{n}", i["path"].rsplit("/", 1)[-1], i["file"].absolute)
                                  for n, i in enumerate(changed)]
    try:
        result = client.multipart(f"/api/v1/projects/{segment(binding.project)}/pushes", "manifest", manifest, uploads)
    except ApiError as exc:
        stale = [str(p.get("path")) for p in exc.problems if p.get("code") == "stale_base"]
        if stale:
            exc.hints.append("Run `devhub pull` to get the newest versions, merge your change, then push again.")
        if tools := [path for path in stale if is_tool_file(path)]:
            exc.hints.append(f"A pull leaves out {', '.join(tools)}: ask the user, who takes one with "
                             "--allow-tool-file NAME. The other files go when you push them by name.")
        raise
    if not dry_run:
        by_path = {i["path"]: i["file"] for i in plan["items"]}
        for entry in result["files"]:
            if entry["version"] is not None and entry["path"] in by_path:
                binding.remember(entry["path"], entry["version"], by_path[entry["path"]].sha256)
        for item in plan["items"]:
            if item["action"] == "unchanged":
                binding.remember(item["path"], item["base_version"], item["file"].sha256)
        binding.save_state()
    head = "Dry run, nothing stored:" if dry_run else f"Pushed revision r{result['revision']}:"
    lines = [head] + [f"  {f['action']:<9} {f['path']}" + (f" (v{f['version']})" if f["version"] else "")
                      for f in result["files"]]
    created = result.get("created_folders") or []  # a server older than 0.3.0 sends none
    if created:
        lines.append(f"{'folders to create' if dry_run else 'created folders'}: {', '.join(created)}")
    out.done("\n".join(lines), {**result, **named})
    return result


def cmd_push(client: Client, out: Out, cwd: Path, paths: list[str], message: str, dry_run: bool,
             restore: bool = False) -> int:
    binding = require_binding(cwd)
    within = [relative_to_root(binding.root, cwd, p) for p in paths]
    listing = list_files(binding.root, within)
    for secret in listing.secrets:
        out.note(f"skipped (secret pattern): {secret}")
    if not listing.files:
        raise CliError("No files to push under " + (", ".join(within) or str(binding.root)) + ".")
    push_files(client, out, binding, listing.files, message, dry_run, restore=restore)
    return 0


def cmd_init(client: Client, out: Out, project: str, source: str, description: str, apply: bool) -> int:
    root = Path(source).resolve()
    if not root.is_dir():
        raise CliError(f"{root} is not a folder.", 2)
    listing = list_files(root)
    folders = folders_of([f.path for f in listing.files])
    lines = [f"Project {project} from {root}:", f"  folders to create ({len(folders)}):"]
    lines += [f"    {f}/" for f in folders] or ["    (none, files go to the root)"]
    lines.append(f"  files to upload: {len(listing.files)} ({sum(f.size for f in listing.files)} bytes)")
    lines += [f"  skipped (secret pattern): {s}" for s in listing.secrets]
    plan = {"project": project, "root": str(root), "folders": folders, "files": [f.path for f in listing.files],
            "skipped_secrets": listing.secrets}
    if not apply:
        out.done("\n".join(lines + ["Dry run. Run again with --yes to create the project and push."]), plan)
        return 0
    out.note("\n".join(lines))
    try:
        client.post("/api/v1/projects", {"name": project, "description": description})
    except ApiError as exc:
        if exc.error_code != "conflict":
            raise
        existing = client.get(f"/api/v1/projects/{segment(project)}/folders")
        if any(f["path"] for f in existing):
            raise CliError(f"Project {project} already exists with a structure; bind it with "
                           f"`devhub bind {project}` and push instead.") from exc
    if folders:
        client.post(f"/api/v1/projects/{segment(project)}/folders:init",
                    {"folders": [{"path": f} for f in folders]})
    binding = write_binding(root, project)
    binding.files.clear()  # a new project: what this folder had in sync with an earlier one of this name is over
    if listing.files:
        push_files(client, out, binding, listing.files, "Initial files from devhub init", dry_run=False)
    else:
        out.done(f"Project {project} created with {len(folders)} folders; no files to push.", plan)
    return 0


def cmd_mkdir(client: Client, out: Out, cwd: Path, path: str, description: str, types: str) -> int:
    """A nested path creates its missing parents on a 0.3.0 server (FR-4); an older one asks for the parent first."""
    binding = require_binding(cwd)
    extensions = [t.strip() for t in types.split(",") if t.strip()]
    folder = client.post(f"/api/v1/projects/{segment(binding.project)}/folders",
                         {"path": path, "description": description, "allowed_extensions": extensions})
    out.done(f"Created folder {folder['path']}/ in {binding.project}.", folder)
    return 0
