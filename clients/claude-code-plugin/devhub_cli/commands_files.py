"""Project file commands: bind, status, init, push, pull, mkdir (requirements FR-14, tech design D5.2, D5.6)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from devhub_cli.config import Binding, CliError, find_binding, require_binding, write_binding
from devhub_cli.http import ApiError, Client, Upload, segment
from devhub_cli.listing import LocalFile, folders_of, list_files, sha256_of
from devhub_cli.output import Out
from devhub_cli.push_plan import left_server, plan_local, removed_note
from devhub_cli.safe_paths import safe_target


def remote_tree(client: Client, project: str, **at: Any) -> tuple[int, dict[str, dict[str, Any]]]:
    """All files of a project at a revision (default newest), following the cursor."""
    files: dict[str, dict[str, Any]] = {}
    cursor: str | None = None
    revision = 0
    while True:
        page = client.get(f"/api/v1/projects/{segment(project)}/tree", cursor=cursor, limit=1000, **at)
        revision = page["revision"]
        files.update({f["path"]: f for f in page["files"]})
        cursor = page.get("next_cursor")
        if not cursor:
            return revision, files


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
        changes = plan_local(binding, list_files(binding.root).files, remote)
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
    plan = plan_local(binding, local, remote, restore)
    removed = [i["path"] for i in plan["items"] if i["action"] == "removed"]
    if removed:
        out.note(removed_note(removed))
    changed = [i for i in plan["items"] if i["action"] not in ("unchanged", "removed")]
    if not changed:
        same = "no other file changed" if removed else "every file equals the newest revision"
        out.done(f"Nothing to push: {same}.", {"revision": None, "files": [], "removed_on_server": removed})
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
        if any(p.get("code") == "stale_base" for p in exc.problems):
            exc.hints.append("Run `devhub pull` to get the newest versions, merge your change, then push again.")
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
    out.done("\n".join(lines), {**result, "removed_on_server": removed})
    return result


def cmd_push(client: Client, out: Out, cwd: Path, paths: list[str], message: str, dry_run: bool,
             restore: bool = False) -> int:
    binding = require_binding(cwd)
    within = [_relative_to_root(binding.root, cwd, p) for p in paths]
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


def cmd_pull(client: Client, out: Out, cwd: Path, folder: str | None, revision: int | None, build: str | None,
             force: bool, prune: bool = False) -> int:
    if prune and (revision is not None or build):
        raise CliError("--prune compares with the newest files: use it without --revision and --build.", 2)
    binding = require_binding(cwd)
    at = {"revision": revision, "build": build}
    rev, remote = remote_tree(client, binding.project, **at)
    prefix = _relative_to_root(binding.root, cwd, folder) if folder else ""
    gone = _gone_files(binding, remote, prefix) if revision is None and not build else {}
    pulled, kept, same = [], [], 0
    for path, entry in sorted(remote.items()):
        if not _below(path, prefix):
            continue
        target = safe_target(binding.root, path)
        if target.is_file():
            local_sha = sha256_of(target)
            if local_sha == entry["sha256"]:
                binding.remember(path, entry["version"], local_sha)
                same += 1
                continue
            _, synced_sha = binding.synced(path)
            if synced_sha != local_sha and not force:
                kept.append(path)  # changed here since the last sync: never overwrite silently
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        client.download(f"/api/v1/projects/{segment(binding.project)}/files/raw", target, entry["sha256"],
                        path=path, version=entry["version"])
        binding.remember(path, entry["version"], entry["sha256"])
        pulled.append(path)
    pruned = _prune(binding, gone) if prune else []
    left = [p for p in gone if p not in pruned]
    binding.save_state()
    lines = [f"Revision r{rev}: {len(pulled)} downloaded, {same} already equal, {len(kept)} kept (changed here)."]
    lines += [f"  downloaded {p}" for p in pulled[:50]]
    lines += [f"  kept       {p} (local changes; push them, or pull with --force to overwrite)" for p in kept]
    lines += [f"  removed    {p} (deleted or moved on the server)" for p in pruned]
    why = "changed here, so kept" if prune else "pull with --prune to remove it here"
    lines += [f"  gone       {p} (deleted or moved on the server; {why})" for p in left]
    out.done("\n".join(lines), {"revision": rev, "downloaded": pulled, "kept": kept, "unchanged": same, "gone": left,
                                "pruned": pruned})
    return 0


def _below(path: str, prefix: str) -> bool:
    return not prefix or path == prefix or path.startswith(prefix + "/")


def _gone_files(binding: Binding, remote: dict[str, dict[str, Any]], prefix: str) -> dict[str, Path]:
    """The files below `prefix` that left the server and are still here; those that are not here either are forgotten."""
    gone: dict[str, Path] = {}
    for path in sorted(left_server(binding, [p for p in binding.files if _below(p, prefix)], remote)):
        target = safe_target(binding.root, path)  # the state file is on this disk, but a path is never trusted
        if target.is_file():
            gone[path] = target
        else:
            binding.files.pop(path)
    return gone


def _prune(binding: Binding, gone: dict[str, Path]) -> list[str]:
    """Deletes each gone file that is still what the server had; a changed one stays. Folders are never deleted."""
    pruned = []
    for path, target in gone.items():
        if sha256_of(target) == binding.synced(path)[1]:
            target.unlink()
            binding.files.pop(path)
            pruned.append(path)
    return pruned


def cmd_mkdir(client: Client, out: Out, cwd: Path, path: str, description: str, types: str) -> int:
    """A nested path creates its missing parents on a 0.3.0 server (FR-4); an older one asks for the parent first."""
    binding = require_binding(cwd)
    extensions = [t.strip() for t in types.split(",") if t.strip()]
    folder = client.post(f"/api/v1/projects/{segment(binding.project)}/folders",
                         {"path": path, "description": description, "allowed_extensions": extensions})
    out.done(f"Created folder {folder['path']}/ in {binding.project}.", folder)
    return 0


def _relative_to_root(root: Path, cwd: Path, given: str) -> str:
    candidate = (cwd / given).resolve()
    try:
        relative = candidate.relative_to(root).as_posix()
    except ValueError as exc:
        raise CliError(f"{given} is outside the bound folder {root}.", 2) from exc
    return "" if relative == "." else relative
