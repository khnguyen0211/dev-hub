"""Build and run commands: publish-build, pull-build, push-run, pull-run (FR-14, tech design D5.3). The files of a
build or run are checked by `record_files.py` before any request (plan 005 D4.4)."""

from __future__ import annotations

import uuid
from collections.abc import Collection
from pathlib import Path
from typing import Any

from devhub_cli import pending_keys
from devhub_cli.build_exists import published_build
from devhub_cli.config import CliError, require_binding
from devhub_cli.http import ApiError, Client, Upload, segment
from devhub_cli.output import Out
from devhub_cli.record_files import record_files
from devhub_cli.safe_paths import safe_target
from devhub_cli.tool_files import ToolFiles, split


def _project(cwd: Path, project: str | None) -> str:
    return project or require_binding(cwd).project


def cmd_publish_build(client: Client, out: Out, cwd: Path, project: str | None, version: str, files: list[str],
                      commit: str | None, notes: str, revision: int | None, allowed: Collection[str] = ()) -> int:
    name = _project(cwd, project)
    paths = record_files(files, "build", cwd, allowed=allowed)
    if (published := published_build(client, name, version, paths)) is not None:
        out.done(f"Build {version} is already published with the same files; nothing was sent.",
                 {**published, "already_published": True})
        return 0
    meta: dict[str, Any] = {"version": version, "client_key": "cli-" + uuid.uuid4().hex, "git_commit": commit,
                            "notes": notes, "revision": revision}
    out.note(f"Uploading {len(paths)} file(s), {sum(p.stat().st_size for p in paths)} bytes…")
    build = client.multipart(f"/api/v1/projects/{segment(name)}/builds", "meta", meta,
                             [Upload(f"file{n}", p.name, p) for n, p in enumerate(paths)])
    lines = [f"Published build {build['version']} of {name} at revision r{build['revision']}:"]
    lines += [f"  {f['name']}  {f['size']} bytes  sha256 {f['sha256']}" for f in build["files"]]
    out.done("\n".join(lines), build)
    return 0


def cmd_pull_build(client: Client, out: Out, cwd: Path, project: str | None, version: str | None, dest: str,
                   allowed: Collection[str] = ()) -> int:
    tools = ToolFiles(allowed)
    name = _project(cwd, project)
    if version:
        build = client.get(f"/api/v1/projects/{segment(name)}/builds/{segment(version)}")["build"]
    else:
        builds = client.get(f"/api/v1/projects/{segment(name)}/builds", limit=1)
        if not builds:
            raise CliError(f"Project {name} has no build yet.")
        build = builds[0]
    folder = safe_target(Path(dest), build["version"], single=True)
    taken = split(tools, folder, [f["name"] for f in build["files"]])
    for file in (f for f in build["files"] if f["name"] in taken):
        out.note(f"Downloading {file['name']} ({file['size']} bytes)…")
        client.download(f"/api/v1/projects/{segment(name)}/builds/{segment(build['version'])}/files/"
                        f"{segment(file['name'])}", safe_target(folder, file["name"], single=True), file["sha256"])
    lines = [f"Build {build['version']} (revision r{build['revision']}) in {folder.resolve()}, SHA-256 verified:"]
    lines += [f"  {name}" for name in taken] + tools.lines()
    out.done("\n".join(lines), {"build": build, "folder": str(folder.resolve()), "left_out": tools.left_out})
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
                 status: str, summary: str, env: list[str], files: list[str], allowed: Collection[str] = ()) -> int:
    project_name = _project(cwd, project)
    paths = record_files(files, "run", cwd, allowed=allowed)
    meta: dict[str, Any] = {"name": name, "build": build, "status": status, "summary": summary,
                            "environment": parse_env(env)}
    upload = pending_keys.fingerprint(client.url, project_name, meta, paths)
    meta["client_key"] = pending_keys.take(upload)  # the key of a try whose answer was lost, so a run is stored once
    try:
        run = client.multipart(f"/api/v1/projects/{segment(project_name)}/runs", "meta", meta,
                               [Upload(f"file{n}", p.name, p) for n, p in enumerate(paths)])
    except ApiError as exc:
        if exc.status < 500:
            pending_keys.done(upload)
        raise
    pending_keys.done(upload)
    lines = [f"Run #{run['number']} {run['name']} ({run['status']}) on build {run['build'] or '-'}: "
             f"{run['error_count']} error line(s)."]
    lines += [f"  {f['name']}  {f['size']} bytes" + (f", {f['error_count']} errors" if f["is_text"] else "")
              for f in run["files"]]
    out.done("\n".join(lines), run)
    return 0


def cmd_pull_run(client: Client, out: Out, cwd: Path, project: str | None, number: int | None, dest: str,
                 allowed: Collection[str] = ()) -> int:
    tools = ToolFiles(allowed)
    name = _project(cwd, project)
    if number is None:
        page = client.get(f"/api/v1/projects/{segment(name)}/runs", limit=1)
        if not page["runs"]:
            raise CliError(f"Project {name} has no run yet.")
        run = page["runs"][0]
    else:
        run = client.get(f"/api/v1/projects/{segment(name)}/runs/{number}")
    folder = Path(dest) / f"run-{run['number']}"
    taken = split(tools, folder, [f["name"] for f in run["files"]])
    for file in (f for f in run["files"] if f["name"] in taken):
        client.download(f"/api/v1/projects/{segment(name)}/runs/{run['number']}/files/{segment(file['name'])}",
                        safe_target(folder, file["name"], single=True), file.get("sha256"))
    lines = [f"Run #{run['number']} {run['name']} ({run['status']}, build {run['build'] or '-'}) in "
             f"{folder.resolve()}, SHA-256 verified:"] + [f"  {name}" for name in taken] + tools.lines()
    out.done("\n".join(lines), {"run": run, "folder": str(folder.resolve()), "left_out": tools.left_out})
    return 0
