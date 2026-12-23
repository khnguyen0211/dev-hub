"""What a push would do with each local file, and which files left the server since this folder last had them
(plan 009 D5.2)."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Collection, Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

from devhub_cli.config import Binding
from devhub_cli.http import ApiError, Client, segment
from devhub_cli.listing import LocalFile
from devhub_cli.names import name_key
from devhub_cli.tool_files import is_tool_file, never_pulled

Remote = dict[str, dict[str, Any]]


def left_server(client: Client, binding: Binding, paths: Iterable[str], remote: Remote, ask_each: bool = False) -> set[str]:
    """Of `paths`, those this folder had in sync and that were deleted or moved on the server since.

    The state file alone is no proof: it may tell of another server, of a project that was deleted and made again, or of
    a server restored from an older backup. So the server's own history decides: the newest version of the path is a
    deletion, and an earlier one is the content this folder had. What `pull --prune` deletes is therefore always
    still on the server.

    That is one request per path, so an answer is remembered in the state, and of the remembered ones only the first is
    asked again: when it still holds, this is the same server. `ask_each` asks for every path, before files are deleted."""
    spelling = {name_key(path): path for path in remote}
    open_paths = [path for path in sorted(paths) if binding.synced(path)[1] is not None and path not in remote
                  and not _one_file(binding.root, path, spelling.get(name_key(path)))]
    known = [] if ask_each else [path for path in open_paths if binding.files[path].get("gone")]
    left: set[str] = set()
    for path in [*known[:1], *(p for p in open_paths if p not in set(known[:1]))]:
        if path in left:
            continue
        history = _history(client, binding.project, path)
        if history is None:  # a path this folder synced and this server never had: the state is about another project
            binding.files.clear()
            return set()
        if history[0]["deleted"] and _holds(history, binding.synced(path)[1]):
            left.update(known if path in known[:1] else [path])
    if new := [path for path in left if not binding.files[path].get("gone")]:
        for path in new:
            binding.files[path]["gone"] = True
        with contextlib.suppress(OSError):  # only a memory: a folder that cannot be written asks again
            binding.save_state()
    return left


def server_had(client: Client, project: str, path: str, sha256: str) -> bool:
    """Whether some version of `path` on the server is this content, so that nothing is lost when it is replaced here."""
    return _holds(_history(client, project, path) or [], sha256)


def _holds(history: list[dict[str, Any]], sha256: str | None) -> bool:
    return any(version["sha256"] == sha256 for version in history)


def server_spelling(binding: Binding, local: list[LocalFile], remote: Remote) -> list[LocalFile]:
    """The local files under the server's spelling where both name one file (Windows): git goes on listing the spelling it
    was told first, and the server refuses a second one. The names of the state count too: of a file that left the server
    since, only the state still knows how the server spelled it."""
    spelling: dict[str, str] = {}
    for path in [*binding.files, *remote]:
        parts = path.split("/")
        spelling.update({name_key("/".join(parts[:n])): "/".join(parts[:n]) for n in range(1, len(parts) + 1)})
    found: dict[str, LocalFile] = {}
    for file in local:
        parts = file.path.split("/")
        for n in range(1, len(parts) + 1):
            here = "/".join(parts[:n])
            there = spelling.get(name_key(here))
            if there and there != here and _one_file(binding.root, here, there):
                parts[:n] = there.split("/")
        path = "/".join(parts)
        found.setdefault(path, replace(file, path=path))
    return list(found.values())


def _history(client: Client, project: str, path: str) -> list[dict[str, Any]] | None:
    """The versions of a path, newest first; None when it never existed."""
    try:
        versions: list[dict[str, Any]] = client.get(f"/api/v1/projects/{segment(project)}/files/versions", path=path)
    except ApiError as exc:
        if exc.status == 404 and exc.error_code == "not_found":
            return None
        raise
    return versions or None


def _one_file(root: Path, path: str, other: str | None) -> bool:
    """Whether the server only changed the letter case of the name and both spellings are one file here (Windows)."""
    if other is None:
        return False
    try:
        return os.path.samefile(root / path, root / other)
    except OSError:
        return False


def plan_local(binding: Binding, local: list[LocalFile], remote: Remote, gone: Collection[str] = ()) -> dict[str, Any]:
    """Compare local files with the server: add, update, unchanged, stale (the server moved on since our base), removed
    (in `gone`: deleted or moved on the server since our last sync, left out) or outdated (a file such as CLAUDE.md that
    nobody changed here and that a pull did not replace, ADR 0031: nothing to send, left out)."""
    items: list[dict[str, Any]] = []
    summary = {"add": 0, "update": 0, "unchanged": 0, "stale": 0, "removed": 0, "outdated": 0}
    for file in local:
        current = remote.get(file.path)
        base: int | None = None
        if current and current["sha256"] == file.sha256:
            action, base = "unchanged", current["version"]
        elif current is None:
            action = "removed" if file.path in gone else "add"
        else:
            base, synced_sha = binding.synced(file.path)
            action = "update" if base == current["version"] else "stale"
            if base and base < current["version"] and synced_sha == file.sha256 and is_tool_file(file.path):
                action = "outdated"
        summary[action] += 1
        items.append({"path": file.path, "action": action, "base_version": base, "file": file})
    return {"items": items, "summary": summary}


def outdated_note(paths: list[str]) -> str:
    """The lines on stderr for files such as CLAUDE.md that are newer on the server and unchanged here."""
    lines = [f"not pushed (newer on the server, unchanged here): {path}" for path in paths]
    if any(not never_pulled(path) for path in paths):
        lines.append("An agent, an editor or the shell obeys such a file by itself: devhub pull --allow-tool-file NAME takes "
                     "the newer one, when the user has read it and wants it.")
    if any(map(never_pulled, paths)):
        lines.append("A file that git would obey (HEAD) is never pulled: read the newer one on the web.")
    return "\n".join(lines)


def removed_note(paths: list[str]) -> str:
    """The lines on stderr for files a push leaves out."""
    lines = [f"not pushed (deleted or moved on the server since your last sync): {path}" for path in paths]
    return "\n".join([*lines, "Remove them here with devhub pull --prune, or send them again with devhub push --restore."])
