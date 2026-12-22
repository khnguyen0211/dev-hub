"""The files of a project as the server has them, and where a local path is in the bound folder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from devhub_cli.config import CliError
from devhub_cli.http import Client, segment


def remote_tree(client: Client, project: str, **at: Any) -> tuple[int, dict[str, dict[str, Any]]]:
    """All files of a project at a revision (default newest), following the cursor. Every page asks for the revision of
    the first one: a file moved between two pages would otherwise be in neither."""
    files: dict[str, dict[str, Any]] = {}
    cursor: str | None = None
    while True:
        page = client.get(f"/api/v1/projects/{segment(project)}/tree", cursor=cursor, limit=1000, **at)
        files.update({f["path"]: f for f in page["files"]})
        cursor = page.get("next_cursor")
        if not cursor:
            return page["revision"], files
        at = {"revision": page["revision"]}


def relative_to_root(root: Path, cwd: Path, given: str) -> str:
    candidate = (cwd / given).resolve()
    try:
        relative = candidate.relative_to(root).as_posix()
    except ValueError as exc:
        raise CliError(f"{given} is outside the bound folder {root}.", 2) from exc
    return "" if relative == "." else relative
