"""`devhub pull`: the server's files into the bound folder, and the files that left the server (plan 009 D5.2)."""

from __future__ import annotations

import os
from collections.abc import Collection
from pathlib import Path
from typing import Any

from devhub_cli.config import Binding, CliError, require_binding
from devhub_cli.http import Client, segment
from devhub_cli.listing import sha256_of
from devhub_cli.names import name_key
from devhub_cli.output import Out
from devhub_cli.push_plan import left_server, server_had
from devhub_cli.remote_tree import relative_to_root, remote_tree
from devhub_cli.safe_paths import safe_target
from devhub_cli.tool_files import ToolFiles


def cmd_pull(client: Client, out: Out, cwd: Path, folder: str | None, revision: int | None, build: str | None,
             force: bool, prune: bool = False, allowed: Collection[str] = ()) -> int:
    tools = ToolFiles(allowed)
    if prune and (revision is not None or build):
        raise CliError("--prune compares with the newest files: use it without --revision and --build.", 2)
    binding = require_binding(cwd)
    at = {"revision": revision, "build": build}
    rev, remote = remote_tree(client, binding.project, **at)
    prefix = relative_to_root(binding.root, cwd, folder) if folder else ""
    newest = revision is None and not build
    gone = _gone_files(client, binding, remote, prefix, prune) if newest else {}
    if newest:
        _take_over_spelling(out, binding, [p for p in remote if _below(p, prefix)])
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
        if tools.leaves_out(binding.root, path):
            continue  # nothing is written, also not over a file that is here
        if target.is_file():
            _, synced_sha = binding.synced(path)
            if not force and (synced_sha != local_sha or not server_had(client, binding.project, path, local_sha)):
                kept.append(path)  # changed here, or synced with a server that lost it: never overwrite the only copy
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
    lines += [f"  kept       {p} (changed here, or not in the server's history of this name; push it, or pull with --force to overwrite)" for p in kept]
    lines += tools.lines()
    lines += [f"  removed    {p} (deleted or moved on the server)" for p in pruned]
    why = "changed here, so kept" if prune else "pull with --prune to remove it here"
    lines += [f"  gone       {p} (deleted or moved on the server; {why})" for p in left]
    out.done("\n".join(lines), {"revision": rev, "downloaded": pulled, "kept": kept, "unchanged": same, "gone": left,
                                "pruned": pruned, "left_out": tools.left_out})
    return 0


def _below(path: str, prefix: str) -> bool:
    """Without letter case, as the server compares: on Windows the folder may be spelled in another way on the disk."""
    key, folder = name_key(path), name_key(prefix)
    return not prefix or key == folder or key.startswith(folder + "/")


def _gone_files(client: Client, binding: Binding, remote: dict[str, dict[str, Any]], prefix: str, prune: bool
                ) -> dict[str, Path]:
    """The files below `prefix` that left the server and are still here; those that are not here either are forgotten."""
    candidates = [p for p in binding.files if _below(p, prefix)]
    gone: dict[str, Path] = {}
    for path in sorted(left_server(client, binding, candidates, remote, ask_each=prune)):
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


def _take_over_spelling(out: Out, binding: Binding, paths: list[str]) -> None:
    """Where the server changed only the letter case of a name and the disk takes both spellings for one file (Windows),
    the local file gets the server's spelling. Windows refuses that while a program is using the folder or the file: the old
    spelling then stays until a later pull, and a push uses the server's all the same (`server_spelling`)."""
    spelling = {name_key(p): p for p in paths}
    for old in [p for p in binding.files if spelling.get(name_key(p), p) != p]:
        new = spelling[name_key(old)]
        before, after = safe_target(binding.root, old), safe_target(binding.root, new)
        if not (before.is_file() and after.is_file() and os.path.samefile(before, after)):
            continue  # two files (Linux): the old one was deleted on the server and is handled as such
        try:
            _rename(binding.root.resolve(), old.split("/"), new.split("/"))
        except OSError as exc:
            out.note(f"{old} keeps its spelling here, the server has {new}: {exc.strerror or exc}")
            continue
        # Only the content is known: the new name counts its versions from 1, so the old number says nothing about it.
        binding.files.setdefault(new, {"sha256": binding.files.pop(old).get("sha256")})


def _rename(folder: Path, old: list[str], new: list[str]) -> None:
    for was, now in zip(old, new):
        if was != now and any(entry.name == was for entry in folder.iterdir()):
            os.rename(folder / was, folder / now)
        folder = folder / now
