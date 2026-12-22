"""What a push would do with each local file, and which files left the server since this folder last had them
(plan 009 D5.2)."""

from __future__ import annotations

import os
from collections.abc import Collection, Iterable
from typing import Any

from devhub_cli.config import Binding
from devhub_cli.http import ApiError, Client, segment
from devhub_cli.listing import LocalFile
from devhub_cli.names import name_key

Remote = dict[str, dict[str, Any]]


def left_server(client: Client, binding: Binding, paths: Iterable[str], remote: Remote) -> set[str]:
    """Of `paths`, those this folder had in sync and that were deleted or moved on the server since.

    The state file alone is no proof: it may tell of another server, of a project that was deleted and made again, or of
    a server restored from an older backup. So the server's own history decides: the newest version of the path is a
    deletion, and an earlier one is the content this folder had. What `pull --prune` deletes is therefore always
    still on the server."""
    spelling = {name_key(path): path for path in remote}
    left = set()
    for path in sorted(paths):
        _, sha = binding.synced(path)
        if sha is None or path in remote or _one_file(binding, path, spelling.get(name_key(path))):
            continue
        history = _history(client, binding.project, path)
        if history is None:  # a path this folder synced and this server never had: the state is about another project
            binding.files.clear()
            return set()
        if history[0]["deleted"] and any(v["sha256"] == sha for v in history):
            left.add(path)
    return left


def _history(client: Client, project: str, path: str) -> list[dict[str, Any]] | None:
    """The versions of a path, newest first; None when it never existed."""
    try:
        versions: list[dict[str, Any]] = client.get(f"/api/v1/projects/{segment(project)}/files/versions", path=path)
    except ApiError as exc:
        if exc.status == 404 and exc.error_code == "not_found":
            return None
        raise
    return versions or None


def _one_file(binding: Binding, path: str, other: str | None) -> bool:
    """Whether the server only changed the letter case of the name and both spellings are one file here (Windows)."""
    if other is None:
        return False
    try:
        return os.path.samefile(binding.root / path, binding.root / other)
    except OSError:
        return False


def plan_local(binding: Binding, local: list[LocalFile], remote: Remote, gone: Collection[str] = ()) -> dict[str, Any]:
    """Compare local files with the server: add, update, unchanged, stale (the server moved on since our base) or removed
    (in `gone`: deleted or moved on the server since our last sync, left out)."""
    items: list[dict[str, Any]] = []
    summary = {"add": 0, "update": 0, "unchanged": 0, "stale": 0, "removed": 0}
    for file in local:
        current = remote.get(file.path)
        base: int | None = None
        if current and current["sha256"] == file.sha256:
            action, base = "unchanged", current["version"]
        elif current is None:
            action = "removed" if file.path in gone else "add"
        else:
            base, _ = binding.synced(file.path)
            action = "update" if base == current["version"] else "stale"
        summary[action] += 1
        items.append({"path": file.path, "action": action, "base_version": base, "file": file})
    return {"items": items, "summary": summary}


def removed_note(paths: list[str]) -> str:
    """The lines on stderr for files a push leaves out."""
    lines = [f"not pushed (deleted or moved on the server since your last sync): {path}" for path in paths]
    return "\n".join([*lines, "Remove them here with devhub pull --prune, or send them again with devhub push --restore."])
