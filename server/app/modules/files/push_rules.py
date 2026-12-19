"""The rules a pushed file must pass, without I/O (plan 005 D5.1 step 4, R4, R5).

`PUSH_RULES` run in order on each item; the first problem of an item is recorded and the item is skipped. Then
`PUSH_BATCH_RULES` look at the whole push. Folder creation is the folder rules' decision (`projects/structure.py`,
asked by `folder_available`), so a push and an explicit creation answer one folder alike; these rules check only
the file itself and the push's own items.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from app.modules.files.problems import FILES, STALE_EXISTS, STALE_GONE, STALE_NEWER
from app.modules.projects.domain import Role, ancestors, extension_allowed, extension_of, parent_of, path_problem
from app.modules.projects.problems import PROJECTS
from app.modules.projects.structure import MAX_NEW_FOLDERS, FolderIndex, FolderRule
from app.shared.names import name_key
from app.shared.problems import COMMON, FILE_WHERE_FOLDER, FOLDER_WHERE_FILE, Problem

SHA256_CHARS = frozenset("0123456789abcdef")


@dataclass(frozen=True, slots=True)
class PushItem:
    path: str
    sha256: str
    size: int
    base_version: int | None


@dataclass(frozen=True, slots=True)
class CurrentFile:
    version: int
    sha256: str | None  # None: the newest version is a deletion


@dataclass(frozen=True, slots=True)
class PushContext:
    folders: FolderIndex
    live: dict[str, str]  # name key → path of each live file whose key a pushed path or one of its folders has
    current: dict[str, CurrentFile]  # exact path → newest version, for the pushed paths
    creates_folders: bool  # the project's push_creates_folders
    role: Role
    max_bytes: int
    project: str


@dataclass
class PushState:
    """What the earlier items of the push left: paths seen, spellings by key, folders planned so far."""

    index: FolderIndex
    seen: set[str] = field(default_factory=set)
    spellings: dict[str, tuple[str, bool]] = field(default_factory=dict)  # key → (spelling, is a file)
    new_folders: list[FolderRule] = field(default_factory=list)

    def remember(self, path: str) -> None:
        for folder in ancestors(path):
            if folder:
                self.spellings.setdefault(name_key(folder), (folder, False))
        self.spellings.setdefault(name_key(path), (path, True))

    def respell(self, path: str) -> str:
        done: list[str] = []
        for segment in path.split("/"):
            known = self.spellings.get(name_key("/".join([*done, segment])))
            done = known[0].split("/") if known else [*done, segment]
        return "/".join(done)


ItemRule = Callable[[PushItem, PushContext, PushState], Problem | None]
BatchRule = Callable[[PushContext, PushState], Problem | None]


def expected_version(item: PushItem, ctx: PushContext) -> int | None:
    """The version the caller must name as base: the live one, or None for a new or deleted file."""
    existing = ctx.current.get(item.path)
    return existing.version if existing is not None and existing.sha256 is not None else None


def listed_once(item: PushItem, _ctx: PushContext, state: PushState) -> Problem | None:
    if item.path not in state.seen:
        return None
    return COMMON.problem("listed_twice", item.path, name=item.path, call="push", item="path")


def valid_path(item: PushItem, _ctx: PushContext, _state: PushState) -> Problem | None:
    reason = path_problem(item.path) or ("is empty" if item.path == "" else None)
    return FILES.problem("invalid_path", item.path, path=item.path, reason=reason) if reason else None


def valid_sha256(item: PushItem, _ctx: PushContext, _state: PushState) -> Problem | None:
    if len(item.sha256) == 64 and set(item.sha256) <= SHA256_CHARS:
        return None
    return FILES.problem("invalid_sha256", item.path, path=item.path)


def no_case_clash_with_push(item: PushItem, _ctx: PushContext, state: PushState) -> Problem | None:
    """Against the earlier items: one key spelt two ways, or a file of one item where a folder of another is."""
    names = [(folder, False) for folder in reversed(ancestors(item.path)) if folder] + [(item.path, True)]
    for name, is_file in names:
        known = state.spellings.get(name_key(name))
        if known is None:
            continue
        spelling, known_is_file = known
        if is_file != known_is_file:
            remedy = (FILE_WHERE_FOLDER if is_file else FOLDER_WHERE_FILE).format(existing=spelling)
            kind = "file" if known_is_file else "folder"
            shown = name if is_file else f"{name}/"
            return COMMON.problem(
                "name_kind_clash", item.path, name=shown, existing=spelling, existing_kind=kind, remedy=remedy
            )
        if spelling != name:
            tail = "" if is_file else "/"
            return COMMON.problem(
                "name_case_clash",
                item.path,
                name=f"{name}{tail}",
                existing=f"{spelling}{tail}",
                suggestion=state.respell(item.path),
            )
    return None


def file_name_free(item: PushItem, ctx: PushContext, state: PushState) -> Problem | None:
    key = name_key(item.path)
    live = ctx.live.get(key)
    if live is not None and live != item.path:
        return COMMON.problem("name_case_clash", item.path, name=item.path, existing=live, suggestion=live)
    folder = state.index.by_key(key)
    if folder is not None and folder.path:
        return COMMON.problem(
            "name_kind_clash",
            item.path,
            name=item.path,
            existing=f"{folder.path}/",
            existing_kind="folder",
            remedy=FILE_WHERE_FOLDER.format(existing=folder.path),
        )
    return None


def folder_available(item: PushItem, ctx: PushContext, state: PushState) -> Problem | None:
    return state.index.creation_problem(
        parent_of(item.path),
        subject=item.path,
        role=ctx.role,
        creates_folders=ctx.creates_folders,
        via="push",
        live_files=ctx.live,
        project=ctx.project,
    )


def type_allowed(item: PushItem, _ctx: PushContext, state: PushState) -> Problem | None:
    parent = parent_of(item.path)
    types = list(state.index.nearest(parent).allowed_extensions)  # a new folder takes its parent's types
    if extension_allowed(item.path, types):
        return None
    return FILES.problem(
        "type_not_allowed",
        item.path,
        folder=parent or "(root)",
        allowed=" ".join(types),
        path=item.path,
        ext=extension_of(item.path) or "a file without an extension",
    )


def within_size(item: PushItem, ctx: PushContext, _state: PushState) -> Problem | None:
    if item.size <= ctx.max_bytes:
        return None
    return FILES.problem("too_large", item.path, path=item.path, size=item.size, limit=ctx.max_bytes)


def not_stale(item: PushItem, ctx: PushContext, _state: PushState) -> Problem | None:
    expected = expected_version(item, ctx)
    return None if item.base_version == expected else stale_problem(item.path, item.base_version, expected)


def stale_problem(path: str, base: int | None, expected: int | None) -> Problem:
    """`stale_base`: the file changed on the server since the caller read it (version `base`)."""
    reason, remedy = STALE_GONE if expected is None else STALE_EXISTS if base is None else STALE_NEWER
    values = {"base": base, "expected": expected}
    return FILES.problem("stale_base", path, path=path, reason=reason.format(**values), remedy=remedy.format(**values))


PUSH_RULES: tuple[ItemRule, ...] = (
    listed_once,
    valid_path,
    valid_sha256,
    no_case_clash_with_push,
    file_name_free,
    folder_available,
    type_allowed,
    within_size,
    not_stale,
)


def new_folder_limit(_ctx: PushContext, state: PushState) -> Problem | None:
    count = len(state.new_folders)
    if count <= MAX_NEW_FOLDERS:
        return None
    return PROJECTS.problem("too_many_new_folders", "", action="push", count=count, limit=MAX_NEW_FOLDERS)


PUSH_BATCH_RULES: tuple[BatchRule, ...] = (new_folder_limit,)
