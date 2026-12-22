"""Folder use cases (plan 005 D5.2): list, create (with its missing parents), set a whole structure, change, remove,
and the folders a push creates (`add_folders`, in the push's transaction).

Every change takes the project lock first, so a push and a dialog never race on one name key; the unique key on
(project, path_key) is the backstop. Whether a folder may be created is decided by `structure.py`, as for a push.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import FOREIGN_KEY_VIOLATION, commit_or_conflict, write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.projects import domain
from app.modules.projects.domain import Permission, Role
from app.modules.projects.models import Folder
from app.modules.projects.problems import PROJECTS
from app.modules.projects.repository import ProjectsRepository
from app.modules.projects.schemas import FolderIn, FolderOut, FolderPatch, ProjectRef, StructureIn
from app.modules.projects.service import ProjectsService
from app.modules.projects.structure import (
    MAX_NEW_FOLDERS,
    FolderIndex,
    FolderRule,
    LiveFileLookup,
    inherited_types,
)
from app.shared.actor import Actor
from app.shared.errors import AppError, Conflict, Forbidden, InvalidInput, NotFound
from app.shared.names import name_key
from app.shared.problems import COMMON, FOLDER_WHERE_FILE, Problem

# The class of each refusal of an explicit creation (D2.2 table); a name clash is a conflict.
REFUSED_AS: dict[str, type[AppError]] = {
    "folder_creation_not_allowed": Forbidden,
    "description_needs_owner": Forbidden,
    "too_many_new_folders": InvalidInput,
}


class FoldersService:
    def __init__(
        self, session: AsyncSession, projects: ProjectsService, activity: ActivityService, live_files: LiveFileLookup
    ) -> None:
        self.session = session
        self.projects = projects
        self.activity = activity
        self.live_files = live_files
        self.repo = ProjectsRepository(session)

    # ---- reads ----------------------------------------------------------------------------------
    async def folders(self, actor: Actor, name: str) -> list[FolderOut]:
        ref = await self.projects.require(actor, name)
        return [_folder_out(f) for f in await self.repo.folders(ref.id)]

    async def index(self, project_id: UUID) -> FolderIndex:
        rows = await self.repo.folders(project_id)
        return FolderIndex.of(FolderRule(f.path, tuple(f.allowed_extensions or ()), f.id) for f in rows)

    async def created_in_revision(self, project_id: UUID, number: int) -> list[str]:
        """The folders the push of revision `number` created, parents first."""
        return await self.repo.folders_created_in(project_id, number)

    # ---- explicit changes -----------------------------------------------------------------------
    async def create_folder(self, actor: Actor, name: str, data: FolderIn) -> FolderOut:
        """The folder and its missing parents (FR-4): owners always, members when the project lets pushes create
        folders (the table of D5.1). Only an owner describes it (ADR 0026). The answer is the folder asked for."""
        ref = await self.projects.require(actor, name)
        path = domain.normalize_folder_path(data.path)
        if path == "":
            raise InvalidInput("The project root exists already.", fix="Give the path of a folder, such as Logs.")
        extensions = domain.normalize_extensions(data.allowed_extensions)  # input checked before the lock
        ref = await self.projects.lock_current(ref)
        index = await self.index(ref.id)
        if (found := index.get(path)) is not None:
            raise Conflict.of(PROJECTS.problem("folder_exists", path, folder=path, folder_id=found.id))
        missing = index.missing(path)
        live = await self.live_files(ref.id, [name_key(p) for p in missing])
        problem = index.creation_problem(
            path,
            subject=path,
            role=ref.role,
            creates_folders=ref.push_creates_folders,
            via="explicit",
            live_files=live,
            project=ref.name,
        )
        # D2.2 keeps this check, though FolderIn.path (400 characters) bounds a path to 200 folders today.
        if problem is None and len(missing) > MAX_NEW_FOLDERS:
            problem = PROJECTS.problem(
                "too_many_new_folders", path, action="folder creation", count=len(missing), limit=MAX_NEW_FOLDERS
            )
        if problem is None and data.description.strip() and ref.role != Role.OWNER:
            problem = PROJECTS.problem("description_needs_owner", path, project=ref.name, folder=path)
        if problem is not None:
            await self.activity.record_refusal(actor, ref.id, "create_folder", "structure", f"{path}/: {problem.code}")
            raise _refusal(problem)
        parents = missing[:-1]

        async def write() -> Folder:
            for parent in parents:
                self.repo.add_folder(ref.id, parent, "", list(inherited_types(index, parent)), False, actor.label)
                index.add(FolderRule(parent, inherited_types(index, parent)))
            row = self.repo.add_folder(ref.id, path, data.description, extensions, data.is_open, actor.label)
            more = f" (with {len(parents)} parent{'s' if len(parents) != 1 else ''})" if parents else ""
            self.activity.record(actor, ref.id, "create_folder", "structure", f"{path}/{more}")
            return row

        folder = await write_or_conflict(self.session, write)
        if folder is None:  # the unique key on (project, path_key): another request made it in between
            raced = (await self.index(ref.id)).by_key(name_key(path))
            spelling, folder_id = (raced.path, raced.id) if raced else (path, None)
            raise Conflict.of(PROJECTS.problem("folder_exists", path, folder=spelling, folder_id=folder_id))
        return _folder_out(folder)

    async def init_structure(self, actor: Actor, name: str, data: StructureIn) -> list[FolderOut]:
        """The whole structure of a project without folders (devhub init), owners only; missing parents are made."""
        ref = await self.projects.require(actor, name, Permission.MANAGE_STRUCTURE)
        await self.projects.lock(ref.id)
        index = await self.index(ref.id)
        if set(index.rules) - {""}:
            raise Conflict.of(PROJECTS.problem("structure_exists", ref.name, project=ref.name))
        wanted: dict[str, FolderIn] = {}
        types: dict[str, list[str]] = {}
        for item in sorted(data.folders, key=lambda f: f.path.count("/")):
            path = domain.normalize_folder_path(item.path)
            checked = domain.normalize_extensions(item.allowed_extensions)  # input checked before any insert
            types.setdefault(path, checked)  # a path listed twice keeps its first entry, as `wanted` does
            for folder in index.missing(path):
                wanted.setdefault(folder, item if folder == path else FolderIn(path=folder))
        problems = await self._structure_clashes(ref, list(wanted))
        if problems:
            raise Conflict(
                f"{len(problems)} folder name(s) of the structure clash; nothing was created.",
                fix="Fix each name as its line says, then send the whole structure again.",
                problems=problems,
            )

        async def write() -> int:
            for path, item in wanted.items():
                # A parent made for a deeper path has no entry in `types` (every type, as today).
                self.repo.add_folder(ref.id, path, item.description, types.get(path, []), item.is_open, actor.label)
            self.activity.record(actor, ref.id, "init_structure", "structure", f"{len(wanted)} folders")
            return len(wanted)

        if await write_or_conflict(self.session, write) is None:
            raise Conflict.of(PROJECTS.problem("structure_exists", ref.name, project=ref.name))
        return [_folder_out(f) for f in await self.repo.folders(ref.id)]

    async def update_folder(self, actor: Actor, name: str, folder_id: UUID, patch: FolderPatch) -> FolderOut:
        ref = await self.projects.require(actor, name, Permission.MANAGE_STRUCTURE)
        await self.projects.lock(ref.id)
        folder = await self._folder(ref, folder_id)
        extensions = (
            domain.normalize_extensions(patch.allowed_extensions) if patch.allowed_extensions is not None else None
        )
        self.repo.update_folder(folder, patch.description, extensions, patch.is_open)
        self.activity.record(actor, ref.id, "update_folder", "structure", f"{folder.path or '(root)'}/")
        await self.session.commit()
        return _folder_out(folder)

    async def delete_folder(self, actor: Actor, name: str, folder_id: UUID) -> None:
        ref = await self.projects.require(actor, name, Permission.MANAGE_STRUCTURE)
        await self.projects.lock(ref.id)
        folder = await self._folder(ref, folder_id)
        if folder.path == "":
            raise Conflict("The project root cannot be removed.", fix="Remove the folders below it instead.")
        children = [f for f in await self.repo.folders(ref.id) if f.path.startswith(folder.path + "/")]
        if children:
            raise Conflict(f"{folder.path}/ has sub-folders.", fix="Remove its sub-folders first, then this folder.")
        path = folder.path
        await self.repo.delete_folder(folder)
        self.activity.record(actor, ref.id, "delete_folder", "structure", f"{path}/")
        if not await commit_or_conflict(self.session, (FOREIGN_KEY_VIOLATION,)):  # file versions point at it
            raise Conflict(
                f"{path}/ has file history and cannot be removed (file versions point at it).",
                fix="Keep the folder: old revisions still read its files. Move new files elsewhere if needed.",
            )

    # ---- for a push -----------------------------------------------------------------------------
    async def add_folders(
        self, ref: ProjectRef, actor: Actor, folders: list[FolderRule], revision: int
    ) -> dict[str, UUID]:
        """In the caller's transaction (the push's): inserts the folders a push planned, parents first, each with
        the types it inherits, an empty description and the push's revision. Answers path → id."""
        made: dict[str, UUID] = {}
        for rule in folders:
            row = await self.repo.insert_folder(ref.id, rule.path, list(rule.allowed_extensions), actor.label, revision)
            made[rule.path] = row.id
        return made

    # ---- helpers --------------------------------------------------------------------------------
    async def _structure_clashes(self, ref: ProjectRef, paths: list[str]) -> list[Problem]:
        """Two paths of one key with two spellings, and a path whose key is a live file (D5.2)."""
        problems: list[Problem] = []
        first: dict[str, str] = {}
        for path in paths:
            seen = first.setdefault(name_key(path), path)
            if seen != path:
                problems.append(
                    COMMON.problem("name_case_clash", path, name=f"{path}/", existing=f"{seen}/", suggestion=seen)
                )
        live = await self.live_files(ref.id, list(first))
        for key, path in first.items():
            if key in live:
                remedy = FOLDER_WHERE_FILE.format(existing=live[key])
                problems.append(
                    COMMON.problem(
                        "name_kind_clash",
                        path,
                        name=f"{path}/",
                        existing=live[key],
                        existing_kind="file",
                        remedy=remedy,
                    )
                )
        return problems

    async def _folder(self, ref: ProjectRef, folder_id: UUID) -> Folder:
        folder = await self.repo.folder(folder_id)
        if folder is None or folder.project_id != ref.id:
            raise NotFound.of(PROJECTS.problem("folder_not_found", str(folder_id), project=ref.name))
        return folder


def _refusal(problem: Problem) -> AppError:
    return REFUSED_AS.get(problem.code, Conflict).of(problem)


def _folder_out(folder: Folder) -> FolderOut:
    return FolderOut(
        id=folder.id,
        path=folder.path,
        description=folder.description,
        allowed_extensions=list(folder.allowed_extensions or []),
        is_open=folder.is_open,
        created_revision=folder.created_revision,
        created_by=folder.created_by,
        created_at=folder.created_at,
    )
