"""Whether a build version is published already, asked before its files are sent (plan 009 D5.3): the same files are a
success, so a command repeated after a lost answer ends well; other files are refused before the first byte."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from devhub_cli.config import CliError
from devhub_cli.http import ApiError, Client, segment
from devhub_cli.listing import sha256_of


class BuildExists(CliError):
    """The version is taken by other files; exit 1, nothing sent."""

    def __init__(self, version: str) -> None:
        super().__init__(f"Build {version} exists already with other files; builds are never replaced.")
        self.fix = f"Publish with a new version, such as {version}-2."

    def lines(self) -> list[str]:
        return [str(self), f"fix:   {self.fix}"]

    def data(self) -> dict[str, Any]:
        return {"code": "conflict", "cause": str(self), "fix": self.fix, "problems": []}


def published_build(client: Client, project: str, version: str, files: list[Path]) -> dict[str, Any] | None:
    """The build of this version when it holds exactly `files`, None when there is no such version yet."""
    try:
        build: dict[str, Any] = client.get(f"/api/v1/projects/{segment(project)}/builds/{segment(version)}")["build"]
    except ApiError as exc:
        if exc.status == 404 and exc.error_code == "not_found":
            return None  # an unknown project answers the same; the upload then says so
        raise
    if not _same_files(build["files"], files):
        raise BuildExists(version)
    return build


def _same_files(published: list[dict[str, Any]], files: list[Path]) -> bool:
    """Names and sizes first: a 4 GB file is only hashed when it may be the same."""
    here = {p.name: p for p in files}
    if {f["name"]: f["size"] for f in published} != {name: p.stat().st_size for name, p in here.items()}:
        return False
    return all(sha256_of(here[f["name"]]) == f["sha256"] for f in published)
