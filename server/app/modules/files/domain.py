"""Push planning without I/O: decides for each file add, update or unchanged, or lists every problem.

A push is accepted as a whole or refused as a whole (ADR 0005); this function is that rule.
"""

from dataclasses import dataclass, field

from app.modules.files.problems import FILES, STALE_EXISTS, STALE_GONE, STALE_NEWER
from app.modules.projects.domain import extension_allowed, extension_of, parent_of, path_problem
from app.shared.problems import Problem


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
    version: int  # the version the push creates (or the current one when unchanged)
    folder_path: str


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
            plan.problems.append(stale_problem(item.path, item.base_version, expected))
            continue
        if existing and live and existing.sha256 == item.sha256:
            plan.files.append(PlannedFile(item.path, "unchanged", existing.version, folder.path))
            continue
        next_version = (existing.version + 1) if existing else 1
        plan.files.append(PlannedFile(item.path, "update" if live else "add", next_version, folder.path))
    return plan


def _item_problem(item: PushItem, folders: dict[str, FolderRule], max_bytes: int, seen: set[str]) -> Problem | None:
    if item.path in seen:
        return FILES.problem("listed_twice", item.path, path=item.path)
    reason = path_problem(item.path)
    if reason or item.path == "":
        return FILES.problem("invalid_path", item.path, path=item.path, reason=reason or "is empty")
    if len(item.sha256) != 64 or any(c not in "0123456789abcdef" for c in item.sha256):
        return FILES.problem("invalid_sha256", item.path, path=item.path)
    folder = folders.get(parent_of(item.path))
    if folder is None:
        return FILES.problem("outside_structure", item.path, folder=parent_of(item.path) or "(root)")
    if not extension_allowed(item.path, folder.allowed_extensions):
        return FILES.problem(
            "type_not_allowed",
            item.path,
            folder=folder.path or "(root)",
            allowed=" ".join(folder.allowed_extensions),
            path=item.path,
            ext=_extension(item.path),
        )
    if item.size > max_bytes:
        return FILES.problem("too_large", item.path, path=item.path, size=item.size, limit=max_bytes)
    return None


def _extension(path: str) -> str:
    return extension_of(path) or "a file without an extension"


def stale_problem(path: str, base: int | None, expected: int | None) -> Problem:
    """`stale_base`: the file changed on the server since the caller read it (version `base`)."""
    if expected is None:
        reason, remedy = STALE_GONE
    elif base is None:
        reason, remedy = STALE_EXISTS
    else:
        reason, remedy = STALE_NEWER
    values = {"base": base, "expected": expected}
    return FILES.problem("stale_base", path, path=path, reason=reason.format(**values), remedy=remedy.format(**values))
