"""`devhub pull`: the server's files into the bound folder, and the files that left the server (plan 009 D5.2)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from devhub_cli.config import Binding, CliError, require_binding
from devhub_cli.http import Client, segment
from devhub_cli.listing import sha256_of
from devhub_cli.names import name_key
from devhub_cli.output import Out
from devhub_cli.push_plan import left_server
from devhub_cli.remote_tree import relative_to_root, remote_tree
from devhub_cli.safe_paths import safe_target


def cmd_pull(client: Client, out: Out, cwd: Path, folder: str | None, revision: int | None, build: str | None,
             force: bool, prune: bool = False) -> int:
    if prune and (revision is not None or build):
        raise CliError("--prune compares with the newest files: use it without --revision and --build.", 2)
    binding = require_binding(cwd)
    at = {"revision": revision, "build": build}
    rev, remote = remote_tree(client, binding.project, **at)
    prefix = relative_to_root(binding.root, cwd, folder) if folder else ""
    newest = revision is None and not build
    gone = _gone_files(client, binding, remote, prefix) if newest else {}
    if newest:
        _take_over_spelling(binding, [p for p in remote if _below(p, prefix)])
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
    left = [p for p, target in gone.items() if p not in pruned and target.is_file()]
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


def _gone_files(client: Client, binding: Binding, remote: dict[str, dict[str, Any]], prefix: str) -> dict[str, Path]:
    """The files below `prefix` that left the server and are still here; those that are not here either are forgotten."""
    gone: dict[str, Path] = {}
    for path in sorted(left_server(client, binding, [p for p in binding.files if _below(p, prefix)], remote)):
        target = safe_target(binding.root, path)  # the state file is on this disk, but a path is never trusted
        if target.is_file():
            gone[path] = target
        else:
            binding.files.pop(path, None)
    return gone


def _prune(binding: Binding, gone: dict[str, Path]) -> list[str]:
    """Deletes each gone file that is still what the server had; a changed one stays. Folders are never deleted."""
    pruned = []
    for path, target in gone.items():
        if not target.is_file():
            binding.files.pop(path, None)  # deleted a moment ago under another spelling
        elif sha256_of(target) == binding.synced(path)[1]:
            target.unlink()
            binding.files.pop(path)
            pruned.append(path)
    return pruned


def _take_over_spelling(binding: Binding, paths: list[str]) -> None:
    """Where the server changed only the letter case of a name and the disk takes both spellings for one file (Windows),
    the local file gets the server's spelling; otherwise the next push sends the old name, which the server refuses."""
    spelling = {name_key(p): p for p in paths}
    for old in [p for p in binding.files if spelling.get(name_key(p), p) != p]:
        new = spelling[name_key(old)]
        before, after = safe_target(binding.root, old), safe_target(binding.root, new)
        if not (before.is_file() and after.is_file() and os.path.samefile(before, after)):
            continue  # two files (Linux): the old one was deleted on the server and is handled as such
        folder = binding.root.resolve()
        for was, now in zip(old.split("/"), new.split("/")):
            if was != now and any(entry.name == was for entry in folder.iterdir()):
                os.rename(folder / was, folder / now)
            folder = folder / now
        entry = binding.files.pop(old)
        binding.files.setdefault(new, entry)
