"""The folder structure as rules without I/O (plan 005 D5.1, R5, R7): which folders a path needs, and whether they may
be created. A push (`files/push_rules.py`) and an explicit creation (`folders_service.py`) ask the same
`FolderIndex.creation_problem`, so a folder is decided once.

`FOLDER_RULES` run in order on each missing folder, parents first; the first problem wins. The clash rules come
before `creation_allowed`, so a misspelt `logs/` is answered "use `Logs/…`" even when the project does not let a
push create folders: that is the fix the caller needs.
"""

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from app.modules.projects.domain import Role, ancestors, parent_of
from app.modules.projects.problems import PROJECTS
from app.shared.names import name_key
from app.shared.problems import COMMON, FOLDER_WHERE_FILE, Problem

MAX_NEW_FOLDERS = 200

# key → spelling of the live file (newest version not a deletion) whose path has that key. Answered by the files
# module and injected by services.py, so projects never imports files.
LiveFileLookup = Callable[[UUID, list[str]], Awaitable[dict[str, str]]]
Via = Literal["push", "explicit"]


@dataclass(frozen=True, slots=True)
class FolderRule:
    path: str
    allowed_extensions: tuple[str, ...] = ()
    id: UUID | None = None  # None for a folder a push plans to create

    @property
    def key(self) -> str:
        return name_key(self.path)


@dataclass(frozen=True, slots=True)
class FolderCreation:
    """One missing folder to judge, with what the rules need to know about the request."""

    folder: str  # the missing folder judged now
    target: str  # the folder the request needs (a file's parent, or the folder asked for)
    subject: str  # the path the problem is about (the pushed file or the asked folder)
    index: "FolderIndex"
    live_files: dict[str, str]
    role: Role
    creates_folders: bool  # the project's push_creates_folders
    via: Via
    project: str


FolderRuleCheck = Callable[[FolderCreation], Problem | None]


def no_case_clash(c: FolderCreation) -> Problem | None:
    existing = c.index.by_key(name_key(c.folder))
    if existing is None or existing.path == c.folder:
        return None
    return COMMON.problem(
        "name_case_clash",
        c.subject,
        name=f"{c.folder}/",
        existing=f"{existing.path}/",
        suggestion=c.index.respell(c.subject),
    )


def no_kind_clash(c: FolderCreation) -> Problem | None:
    live = c.live_files.get(name_key(c.folder))
    if live is None:
        return None
    return COMMON.problem(
        "name_kind_clash",
        c.subject,
        name=f"{c.folder}/",
        existing=live,
        existing_kind="file",
        remedy=FOLDER_WHERE_FILE.format(existing=live),
    )


def creation_allowed(c: FolderCreation) -> Problem | None:
    """One rule for every way in (D5.1 table): a push needs the setting; an explicit creation by a member too."""
    if c.creates_folders:
        return None
    if c.via == "push":
        return PROJECTS.problem("outside_structure", c.subject, folder=c.target)
    if c.role is Role.OWNER:
        return None
    return PROJECTS.problem("folder_creation_not_allowed", c.subject, project=c.project, folder=c.target)


FOLDER_RULES: tuple[FolderRuleCheck, ...] = (no_case_clash, no_kind_clash, creation_allowed)


@dataclass
class FolderIndex:
    """The folders of one project by exact path and by name key. The root ('') always exists."""

    rules: dict[str, FolderRule] = field(default_factory=dict)
    keys: dict[str, FolderRule] = field(default_factory=dict)

    @classmethod
    def of(cls, rules: Iterable[FolderRule]) -> "FolderIndex":
        index = cls()
        for rule in rules:
            index.add(rule)
        if "" not in index.rules:
            index.add(FolderRule(""))
        return index

    def add(self, rule: FolderRule) -> None:
        self.rules[rule.path] = rule
        self.keys.setdefault(rule.key, rule)

    def copy(self) -> "FolderIndex":
        return FolderIndex(dict(self.rules), dict(self.keys))

    def get(self, path: str) -> FolderRule | None:
        return self.rules.get(path)

    def by_key(self, key: str) -> FolderRule | None:
        return self.keys.get(key)

    def missing(self, path: str) -> list[str]:
        """The folder and its ancestors that do not exist with this exact spelling, parents first, root excluded."""
        chain = [*reversed(ancestors(path)), path] if path else []
        return [p for p in chain if p and p not in self.rules]

    def nearest(self, path: str) -> FolderRule:
        """The folder itself when it exists, else its nearest existing ancestor (the root at worst)."""
        for candidate in [path, *ancestors(path)]:
            if (found := self.rules.get(candidate)) is not None:
                return found
        return self.rules[""]

    def respell(self, path: str) -> str:
        """The path with every leading folder written as it exists (by key), for the fix of a case clash."""
        done: list[str] = []
        for segment in path.split("/"):
            known = self.keys.get(name_key("/".join([*done, segment])))
            done = known.path.split("/") if known is not None and known.path else [*done, segment]
        return "/".join(done)

    def creation_problem(
        self,
        target: str,
        *,
        subject: str,
        role: Role,
        creates_folders: bool,
        via: Via,
        live_files: dict[str, str],
        project: str,
    ) -> Problem | None:
        """The first problem of creating `target` and its missing ancestors (FOLDER_RULES on each, parents first)."""
        for folder in self.missing(target):
            creation = FolderCreation(folder, target, subject, self, live_files, role, creates_folders, via, project)
            for rule in FOLDER_RULES:
                if (problem := rule(creation)) is not None:
                    return problem
        return None


def inherited_types(index: FolderIndex, folder: str) -> tuple[str, ...]:
    """The file types a new folder takes: those of its nearest existing ancestor (empty: every type)."""
    return index.nearest(parent_of(folder)).allowed_extensions


def planned(index: FolderIndex, folders: list[str]) -> list[FolderRule]:
    """Rules for new folders, parents first, each inheriting from the folder above it (added to the index)."""
    made: list[FolderRule] = []
    for folder in folders:
        rule = FolderRule(folder, inherited_types(index, folder))
        index.add(rule)
        made.append(rule)
    return made
