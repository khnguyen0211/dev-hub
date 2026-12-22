"""Where the CLI finds its bound project and local sync state (the server and the sign-in: `credentials.py`).

- Binding: `.dev-hub.json` in the bound folder, `{"project": "<name>"}`; found by walking up from the current
  folder, like git finds `.git`. Holds no secret, so it may be committed.
- Sync state: `.dev-hub/state.json` next to the binding, `{"project": "<name>", "files": {path: {"version": n, "sha256":
  h}}}`: the version of each file this folder last pushed or pulled, used as the push's base version. Local to this copy;
  the CLI never uploads it. Binding the folder to another project starts an empty one. That a file was synced is not
  proof that it was synced with today's server: before anything is deleted the server is asked (`push_plan.py`).
"""

from __future__ import annotations

import json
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


def check_url(url: str) -> str:
    """The address of a dev-hub, without a trailing slash; plain http only where nobody else listens."""
    from devhub_cli.safe_paths import plain_http_allowed  # late import: safe_paths imports CliError from here

    url = url.strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise CliError(f"The dev-hub address starts with http:// or https://, got {url!r}.", 2)
    if url.startswith("http://") and not plain_http_allowed(url):
        raise CliError(f"{url} is plain http to a public host: the sign-in would travel unencrypted. "
                       "Use https:// (plain http is allowed only for localhost and the local network).", 2)
    return url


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
        temp.write_text(json.dumps({"project": self.project, "files": self.files}, indent=1, sort_keys=True), encoding="utf-8")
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
        if state.get("project", project) != project:  # the binding file was replaced, by a git checkout for example
            return Binding(root=root, project=project)
        files = {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, dict)}
    return Binding(root=root, project=project, files=files)


def write_binding(root: Path, project: str) -> Binding:
    path = root / BINDING_FILE
    before = _bound_project(path)
    path.write_text(json.dumps({"project": project}, indent=2) + "\n", encoding="utf-8")
    if before is not None and before != project:  # said here, since plugins before 0.4.0 wrote no name into the state
        (root / STATE_DIR / STATE_FILE).unlink(missing_ok=True)
    return load_binding(root)


def _bound_project(path: Path) -> str | None:
    try:
        return str(json.loads(path.read_text(encoding="utf-8"))["project"])
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        return ""  # it was bound to something that cannot be read any more: another project, to be safe
