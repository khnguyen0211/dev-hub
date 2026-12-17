"""Where the CLI finds its server, token, bound project and local sync state.

- Server and token: environment `DEVHUB_URL`, `DEVHUB_TOKEN` (or --url/--token). Never written to disk.
- Binding: `.dev-hub.json` in the bound folder, `{"project": "<name>"}`; found by walking up from the current
  folder, like git finds `.git`. Holds no secret, so it may be committed.
- Sync state: `.dev-hub/state.json` next to the binding, `{"files": {path: {"version": n, "sha256": h}}}`:
  the version of each file this machine last pushed or pulled, used as the push's base version.
  Machine-local; the CLI never uploads it.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

BINDING_FILE = ".dev-hub.json"
STATE_DIR = ".dev-hub"
STATE_FILE = "state.json"


class CliError(Exception):
    """An error the CLI reports in one line and exits with code 1 (2 for usage errors)."""

    def __init__(self, message: str, code: int = 1) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Server:
    url: str
    token: str


def server_from(url: str | None, token: str | None) -> Server:
    url = (url or os.environ.get("DEVHUB_URL", "")).strip().rstrip("/")
    token = (token or os.environ.get("DEVHUB_TOKEN", "")).strip()
    if not url:
        raise CliError("Set DEVHUB_URL to the dev-hub address, e.g. https://devhub.example.com.", 2)
    if not url.startswith(("http://", "https://")):
        raise CliError(f"DEVHUB_URL must start with http:// or https://, got {url!r}.", 2)
    if url.startswith("http://"):
        from devhub_cli.safe_paths import plain_http_allowed  # late import: safe_paths imports CliError from here

        if not plain_http_allowed(url):
            raise CliError(f"DEVHUB_URL {url} is plain http to a public host: the token would travel unencrypted. "
                           "Use https:// (plain http is allowed only for localhost and the local network).", 2)
    if not token:
        raise CliError("Set DEVHUB_TOKEN to this machine's token (the owner creates it under Projects → Machines).", 2)
    return Server(url=url, token=token)


@dataclass
class Binding:
    root: Path
    project: str
    files: dict[str, dict[str, object]] = field(default_factory=dict)

    @property
    def state_path(self) -> Path:
        return self.root / STATE_DIR / STATE_FILE

    def synced(self, path: str) -> tuple[int | None, str | None]:
        entry = self.files.get(path)
        if not entry:
            return None, None
        version = entry.get("version")
        sha = entry.get("sha256")
        return (version if isinstance(version, int) else None, sha if isinstance(sha, str) else None)

    def remember(self, path: str, version: int, sha256: str) -> None:
        self.files[path] = {"version": version, "sha256": sha256}

    def save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.state_path.with_suffix(".tmp")
        temp.write_text(json.dumps({"files": self.files}, indent=1, sort_keys=True), encoding="utf-8")
        temp.replace(self.state_path)


def find_binding(start: Path) -> Binding | None:
    for folder in [start, *start.parents]:
        candidate = folder / BINDING_FILE
        if candidate.is_file():
            return load_binding(folder)
    return None


def require_binding(start: Path) -> Binding:
    binding = find_binding(start)
    if binding is None:
        raise CliError("This folder is not bound to a project. Run `devhub bind <project>` in the project folder.", 2)
    return binding


def load_binding(root: Path) -> Binding:
    try:
        data = json.loads((root / BINDING_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CliError(f"{root / BINDING_FILE} is not valid JSON: {exc}") from exc
    project = data.get("project") if isinstance(data, dict) else None
    if not isinstance(project, str) or not project:
        raise CliError(f"{root / BINDING_FILE} has no \"project\" name.")
    files: dict[str, dict[str, object]] = {}
    state_path = root / STATE_DIR / STATE_FILE
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CliError(f"{state_path} is corrupt ({exc}); delete it and run `devhub pull` to rebuild it.") from exc
        raw = state.get("files") if isinstance(state, dict) else None
        if not isinstance(raw, dict):
            raise CliError(f"{state_path} has no \"files\" map; delete it and run `devhub pull` to rebuild it.")
        files = {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, dict)}
    return Binding(root=root, project=project, files=files)


def write_binding(root: Path, project: str) -> Binding:
    (root / BINDING_FILE).write_text(json.dumps({"project": project}, indent=2) + "\n", encoding="utf-8")
    return load_binding(root)
