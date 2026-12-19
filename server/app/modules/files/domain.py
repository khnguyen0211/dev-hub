"""Push planning without I/O: runs the push rules, then decides for each file add, update or unchanged and which
folders the push creates, or lists every problem (plan 005 D5.1).

A push is accepted as a whole or refused as a whole (ADR 0005); this function is that rule.
"""

from dataclasses import dataclass, field
from uuid import UUID

from app.modules.files.push_rules import (
    PUSH_BATCH_RULES,
    PUSH_RULES,
    CurrentFile,
    PushContext,
    PushItem,
    PushState,
    expected_version,
    stale_problem,
)
from app.modules.projects.domain import parent_of, path_problem
from app.modules.projects.structure import FolderRule, planned
from app.shared.problems import Problem

__all__ = ["CurrentFile", "PlannedFile", "PushContext", "PushItem", "PushPlan", "plan_push", "stale_problem"]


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
    new_folders: list[FolderRule] = field(default_factory=list)  # parents first, with the types they inherit
    total: int = 0  # the number of paths the push lists
    folder_ids: dict[str, UUID] = field(default_factory=dict)  # path → id of the folders that exist

    @property
    def only_stale(self) -> bool:
        return bool(self.problems) and all(p.code == "stale_base" for p in self.problems)

    @property
    def changed(self) -> list[PlannedFile]:
        return [f for f in self.files if f.action != "unchanged"]

    @property
    def new_folder_paths(self) -> list[str]:
        return [f.path for f in self.new_folders]

    def refusal_cause(self) -> str:
        """D4.3: "1 of 2 paths has a problem; nothing was stored." (a problem of the whole push has no path)."""
        paths = len({p.subject for p in self.problems if p.subject})
        if paths == 0:
            return "The push as a whole has a problem; nothing was stored."
        verb = "has" if paths == 1 else "have"
        return f"{paths} of {self.total} path{'s' if self.total != 1 else ''} {verb} a problem; nothing was stored."


def plan_push(items: list[PushItem], ctx: PushContext) -> PushPlan:
    plan = PushPlan(total=len(items))
    state = PushState(index=ctx.folders.copy())
    for item in items:
        problem = next((p for rule in PUSH_RULES if (p := rule(item, ctx, state)) is not None), None)
        state.seen.add(item.path)
        if not path_problem(item.path) and item.path:
            state.remember(item.path)
        if problem is not None:
            plan.problems.append(problem)
            continue
        parent = parent_of(item.path)
        # A folder planned for an earlier item exists for the later ones: two files of one new folder create it once.
        state.new_folders += planned(state.index, state.index.missing(parent))
        plan.files.append(_planned_file(item, ctx, parent))
    plan.problems += [p for rule in PUSH_BATCH_RULES if (p := rule(ctx, state)) is not None]
    # Code-point order by path: parents first (a prefix sorts before its extensions), and the order a retry reads
    # back from created_revision (D10.17), whatever the order of the items.
    plan.new_folders = sorted(state.new_folders, key=lambda f: f.path)
    plan.folder_ids = {r.path: r.id for r in ctx.folders.rules.values() if r.id is not None}
    return plan


def _planned_file(item: PushItem, ctx: PushContext, folder: str) -> PlannedFile:
    existing = ctx.current.get(item.path)
    live = expected_version(item, ctx) is not None
    if existing is not None and live and existing.sha256 == item.sha256:
        return PlannedFile(item.path, "unchanged", existing.version, folder)
    next_version = existing.version + 1 if existing is not None else 1  # a deleted file continues its versions
    return PlannedFile(item.path, "update" if live else "add", next_version, folder)
