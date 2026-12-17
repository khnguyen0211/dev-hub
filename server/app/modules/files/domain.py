"""Push planning without I/O: decides for each file add, update or unchanged, or lists every problem.

A push is accepted as a whole or refused as a whole (ADR 0005); this function is that rule.
"""

from dataclasses import dataclass, field

from app.modules.projects.domain import extension_allowed, parent_of, path_problem


@dataclass(frozen=True, slots=True)
class FolderRule:
    path: str
    allowed_extensions: list[str]


@dataclass(frozen=True, slots=True)
class CurrentFile:
    version: int
    sha256: str | None  # None: the newest version is a deletion


@dataclass(frozen=True, slots=True)
class PushItem:
    path: str
    sha256: str
    size: int
    base_version: int | None


@dataclass(frozen=True, slots=True)
class PlannedFile:
    path: str
    action: str  # add | update | unchanged
    version: int | None  # the version the push creates (or the current one when unchanged)
    folder_path: str


@dataclass(frozen=True, slots=True)
class Problem:
    path: str
    code: str
    message: str


@dataclass
class PushPlan:
    files: list[PlannedFile] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)

    @property
    def only_stale(self) -> bool:
        return bool(self.problems) and all(p.code == "stale_base" for p in self.problems)

    @property
    def changed(self) -> list[PlannedFile]:
        return [f for f in self.files if f.action != "unchanged"]


def plan_push(
    items: list[PushItem], folders: dict[str, FolderRule], current: dict[str, CurrentFile], max_bytes: int
) -> PushPlan:
    plan = PushPlan()
    seen: set[str] = set()
    for item in items:
        problem = _item_problem(item, folders, max_bytes, seen)
        seen.add(item.path)
        if problem:
            plan.problems.append(problem)
            continue
        folder = folders[parent_of(item.path)]
        existing = current.get(item.path)
        live = existing is not None and existing.sha256 is not None
        expected = existing.version if (existing and live) else None
        if item.base_version != expected:
            plan.problems.append(Problem(item.path, "stale_base", _stale_message(item.base_version, expected)))
            continue
        if existing and live and existing.sha256 == item.sha256:
            plan.files.append(PlannedFile(item.path, "unchanged", existing.version, folder.path))
            continue
        next_version = (existing.version + 1) if existing else 1
        plan.files.append(PlannedFile(item.path, "update" if live else "add", next_version, folder.path))
    return plan


def _item_problem(item: PushItem, folders: dict[str, FolderRule], max_bytes: int, seen: set[str]) -> Problem | None:
    if item.path in seen:
        return Problem(item.path, "invalid_path", "listed twice in the same push")
    reason = path_problem(item.path)
    if reason or item.path == "":
        return Problem(item.path, "invalid_path", f"path {reason or 'is empty'}")
    if len(item.sha256) != 64 or any(c not in "0123456789abcdef" for c in item.sha256):
        return Problem(item.path, "invalid_path", "sha256 must be 64 lowercase hex characters")
    folder = folders.get(parent_of(item.path))
    if folder is None:
        target = parent_of(item.path) or "(root)"
        return Problem(
            item.path,
            "outside_structure",
            f"folder {target}/ is not in the project structure; only the owner adds folders",
        )
    if not extension_allowed(item.path, folder.allowed_extensions):
        allowed = " ".join(folder.allowed_extensions)
        return Problem(item.path, "type_not_allowed", f"folder {folder.path or '(root)'}/ takes only {allowed}")
    if item.size > max_bytes:
        return Problem(item.path, "too_large", f"{item.size} bytes is over the limit of {max_bytes}")
    return None


def _stale_message(base: int | None, expected: int | None) -> str:
    if expected is None:
        return f"based on version {base}, but the file no longer exists; pull, then push it as a new file"
    if base is None:
        return f"the file already exists at version {expected}; pull it, merge, and push with base_version {expected}"
    return f"based on version {base}, but version {expected} is newer; pull it, merge, and push again"
