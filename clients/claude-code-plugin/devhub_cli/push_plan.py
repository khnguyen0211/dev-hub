"""What a push would do with each local file, and which files left the server since this folder last had them
(plan 009 D5.2)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from devhub_cli.config import Binding
from devhub_cli.listing import LocalFile
from devhub_cli.record_files import name_key

Remote = dict[str, dict[str, Any]]


def left_server(binding: Binding, paths: Iterable[str], remote: Remote) -> set[str]:
    """Of `paths`, those this folder once had in sync and the server no longer has. A file that only changed the letter
    case of its name is still there: on Windows both spellings are one file, which a prune must not delete."""
    keys = {name_key(path) for path in remote}
    return {p for p in paths if binding.synced(p)[0] is not None and p not in remote and name_key(p) not in keys}


def plan_local(binding: Binding, local: list[LocalFile], remote: Remote, restore: bool = False) -> dict[str, Any]:
    """Compare local files with the server: add, update, unchanged, stale (the server moved on since our base) or removed
    (deleted or moved on the server since our last sync: left out, or added again with `restore`)."""
    items: list[dict[str, Any]] = []
    summary = {"add": 0, "update": 0, "unchanged": 0, "stale": 0, "removed": 0}
    gone = set() if restore else left_server(binding, (f.path for f in local), remote)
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
