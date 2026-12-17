"""Build and run commands: publish-build, pull-build, push-run, pull-run (FR-14, tech design D5.3)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from devhub_cli.config import CliError, require_binding
from devhub_cli.http import Client, Upload, segment
from devhub_cli.output import Out
from devhub_cli.safe_paths import safe_target


def _project(cwd: Path, project: str | None) -> str:
    return project or require_binding(cwd).project


def _collect(paths: list[str]) -> list[Path]:
    """Files given directly, plus every file inside given folders (sorted, links skipped)."""
    found: list[Path] = []
    for given in paths:
        path = Path(given)
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            found += sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink())
        else:
            raise CliError(f"{given} does not exist.", 2)
    if not found:
        raise CliError("No files given.", 2)
    names = [p.name for p in found]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        raise CliError("File names must be unique within one upload; duplicates: " + ", ".join(duplicates), 2)
    return found


def cmd_publish_build(client: Client, out: Out, cwd: Path, project: str | None, version: str, files: list[str],
                      commit: str | None, notes: str, revision: int | None) -> int:
    name = _project(cwd, project)
    paths = _collect(files)
    meta: dict[str, Any] = {"version": version, "client_key": "cli-" + uuid.uuid4().hex, "git_commit": commit,
                            "notes": notes, "revision": revision}
    out.note(f"Uploading {len(paths)} file(s), {sum(p.stat().st_size for p in paths)} bytes…")
    build = client.multipart(f"/api/v1/projects/{segment(name)}/builds", "meta", meta,
                             [Upload(f"file{n}", p.name, p) for n, p in enumerate(paths)])
    lines = [f"Published build {build['version']} of {name} at revision r{build['revision']}:"]
    lines += [f"  {f['name']}  {f['size']} bytes  sha256 {f['sha256']}" for f in build["files"]]
    out.done("\n".join(lines), build)
    return 0


def cmd_pull_build(client: Client, out: Out, cwd: Path, project: str | None, version: str | None, dest: str) -> int:
    name = _project(cwd, project)
    if version:
        build = client.get(f"/api/v1/projects/{segment(name)}/builds/{segment(version)}")["build"]
    else:
        builds = client.get(f"/api/v1/projects/{segment(name)}/builds", limit=1)
        if not builds:
            raise CliError(f"Project {name} has no build yet.")
        build = builds[0]
    folder = safe_target(Path(dest), build["version"], single=True)
    for file in build["files"]:
        out.note(f"Downloading {file['name']} ({file['size']} bytes)…")
        client.download(f"/api/v1/projects/{segment(name)}/builds/{segment(build['version'])}/files/"
                        f"{segment(file['name'])}", safe_target(folder, file["name"], single=True), file["sha256"])
    lines = [f"Build {build['version']} (revision r{build['revision']}) in {folder.resolve()}, SHA-256 verified:"]
    lines += [f"  {f['name']}" for f in build["files"]]
    out.done("\n".join(lines), {"build": build, "folder": str(folder.resolve())})
    return 0


def parse_env(pairs: list[str]) -> dict[str, str]:
    environment: dict[str, str] = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep or not key.strip():
            raise CliError(f"--env takes key=value, got {pair!r}.", 2)
        environment[key.strip()] = value.strip()
    return environment


def cmd_push_run(client: Client, out: Out, cwd: Path, project: str | None, name: str, build: str | None,
                 status: str, summary: str, env: list[str], files: list[str]) -> int:
    project_name = _project(cwd, project)
    paths = _collect(files)
    meta = {"name": name, "client_key": "cli-" + uuid.uuid4().hex, "build": build, "status": status,
            "summary": summary, "environment": parse_env(env)}
    run = client.multipart(f"/api/v1/projects/{segment(project_name)}/runs", "meta", meta,
                           [Upload(f"file{n}", p.name, p) for n, p in enumerate(paths)])
    lines = [f"Run #{run['number']} {run['name']} ({run['status']}) on build {run['build'] or '-'}: "
             f"{run['error_count']} error line(s)."]
    lines += [f"  {f['name']}  {f['size']} bytes" + (f", {f['error_count']} errors" if f["is_text"] else "")
              for f in run["files"]]
    out.done("\n".join(lines), run)
    return 0


def cmd_pull_run(client: Client, out: Out, cwd: Path, project: str | None, number: int | None, dest: str) -> int:
    name = _project(cwd, project)
    if number is None:
        page = client.get(f"/api/v1/projects/{segment(name)}/runs", limit=1)
        if not page["runs"]:
            raise CliError(f"Project {name} has no run yet.")
        run = page["runs"][0]
    else:
        run = client.get(f"/api/v1/projects/{segment(name)}/runs/{number}")
    folder = Path(dest) / f"run-{run['number']}"
    for file in run["files"]:
        client.download(f"/api/v1/projects/{segment(name)}/runs/{run['number']}/files/{segment(file['name'])}",
                        safe_target(folder, file["name"], single=True), file.get("sha256"))
    lines = [f"Run #{run['number']} {run['name']} ({run['status']}, build {run['build'] or '-'}) in "
             f"{folder.resolve()}, SHA-256 verified:"] + [f"  {f['name']}" for f in run["files"]]
    out.done("\n".join(lines), {"run": run, "folder": str(folder.resolve())})
    return 0
