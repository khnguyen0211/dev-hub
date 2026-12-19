"""Project use cases: projects, the owners' folder structure, and the access check every module uses.

The users of a project and their roles: `project_users.py`."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import FOREIGN_KEY_VIOLATION, commit_or_conflict, write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.projects import domain
from app.modules.projects.domain import Permission, Role
from app.modules.projects.models import Folder, Project
from app.modules.projects.problems import PROJECTS
from app.modules.projects.repository import ProjectsRepository
from app.modules.projects.schemas import (
    FolderIn,
    FolderOut,
    FolderPatch,
    ProjectInfo,
    ProjectOut,
    ProjectRef,
    StructureIn,
)
from app.shared.actor import Actor, require_web_session
from app.shared.errors import Conflict, Forbidden, InvalidInput, NotFound


class ProjectsService:
    def __init__(self, session: AsyncSession, activity: ActivityService) -> None:
        self.session = session
        self.activity = activity
        self.repo = ProjectsRepository(session)

    # ---- access ---------------------------------------------------------------------------------
    async def require(self, actor: Actor, name: str, permission: Permission = Permission.READ) -> ProjectRef:
        """The project with the caller's role, or NotFound when it is not visible, Forbidden when not allowed."""
        project = await self.repo.by_name(actor.workspace_id, name)
        found = await self.repo.role_of(project.id, actor.user_id) if project else None
        if project is None or found is None:  # no difference in the answer: the name of a project is not leaked
            raise NotFound.of(PROJECTS.problem("project_not_visible", name, name=name, user=actor.name))
        role = Role(found)
        if not domain.allows(role, permission):
            raise Forbidden.of(
                PROJECTS.problem("needs_owner", name, user=actor.name, role=role, project=name, action=permission)
            )
        return ProjectRef(project.id, project.workspace_id, project.name, role)

    async def lock(self, project_id: UUID) -> None:
        """Row lock on the project until the transaction ends (serializes revision and run numbering).

        FOR NO KEY UPDATE, so inserts elsewhere that reference the project (foreign-key checks take KEY SHARE)
        are not blocked, including the refusal activity written in its own transaction."""
        await self.repo.lock(project_id)

    # ---- projects -------------------------------------------------------------------------------
    async def create(self, actor: Actor, name: str, description: str) -> ProjectOut:
        """Any user may; whoever creates a project is its owner (FR-1)."""
        domain.validate_project_name(name)

        async def write() -> Project:
            row = await self.repo.add(actor.workspace_id, name, description, actor.label)
            await self.repo.insert_user(row.id, actor.user_id, Role.OWNER)
            self.activity.record(actor, row.id, "create_project", "project", f"created {name}")
            return row

        taken = await self.repo.by_name(actor.workspace_id, name) is not None
        project = None if taken else await write_or_conflict(self.session, write)
        if project is None:  # also when a parallel request created it first
            raise Conflict(f"A project named {name} exists already.", fix="Choose another name, or open that project.")
        return _project_out(project, Role.OWNER, actor)

    async def list_visible(self, actor: Actor) -> list[ProjectOut]:
        return [_project_out(p, Role(r), actor) for p, r in await self.repo.of_user(actor.user_id)]

    async def get(self, actor: Actor, name: str) -> ProjectOut:
        ref = await self.require(actor, name)
        project = await self.repo.by_id(ref.id)
        return _project_out(project, ref.role, actor)  # type: ignore[arg-type]

    async def infos(self, ids: list[UUID]) -> dict[UUID, ProjectInfo]:
        """For other modules (invitations): the names of projects they hold an id of."""
        return {p.id: ProjectInfo(p.id, p.workspace_id, p.name) for p in await self.repo.by_ids(ids)}

    async def names_for(self, user_id: UUID, ids: list[UUID]) -> dict[UUID, str]:
        """The names of those projects in `ids` the user has a role in."""
        return {p.id: p.name for p, _ in await self.repo.of_user(user_id) if p.id in ids}

    # ---- structure ------------------------------------------------------------------------------
    async def folders(self, actor: Actor, name: str) -> list[FolderOut]:
        ref = await self.require(actor, name)
        return [_folder_out(f) for f in await self._folders(ref.id)]

    async def folder_rows(self, project_id: UUID) -> list[Folder]:
        """For other modules (files): the structure of a project already checked with `require`."""
        return await self._folders(project_id)

    async def create_folder(self, actor: Actor, name: str, data: FolderIn) -> FolderOut:
        ref = await self.require(actor, name)
        path = domain.normalize_folder_path(data.path)
        existing = {f.path: f for f in await self._folders(ref.id)}
        if not domain.allows(ref.role, Permission.MANAGE_STRUCTURE):
            open_paths = {p for p, f in existing.items() if f.is_open}
            if not domain.member_may_create_folder(path, open_paths):
                await self.activity.record_refusal(
                    actor,
                    ref.id,
                    "create_folder",
                    "structure",
                    f"{path}/: members create folders only inside an open folder",
                )
                raise Forbidden(
                    f"{actor.name} is a member; members create folders only inside an open folder.",
                    fix="Use an existing folder, or ask a project owner to add it.",
                )
        folder = self._new_folder(ref, actor, path, data, existing)
        self.activity.record(actor, ref.id, "create_folder", "structure", f"{path}/")
        await self.session.commit()
        return _folder_out(folder)

    async def init_structure(self, actor: Actor, name: str, data: StructureIn) -> list[FolderOut]:
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        existing = {f.path: f for f in await self._folders(ref.id)}
        if set(existing) - {""}:
            raise Conflict(
                f"{name} already has a structure; a structure is set at once only in an empty project.",
                fix="Add folders one by one (devhub mkdir, or the web).",
            )
        for item in sorted(data.folders, key=lambda f: f.path.count("/")):
            path = domain.normalize_folder_path(item.path)
            if path in existing:
                continue
            for ancestor in reversed(domain.ancestors(path)):  # create missing parents first
                if ancestor not in existing:
                    existing[ancestor] = self._new_folder(ref, actor, ancestor, FolderIn(path=ancestor), existing)
            existing[path] = self._new_folder(ref, actor, path, item, existing)
        self.activity.record(actor, ref.id, "init_structure", "structure", f"{len(existing) - 1} folders")
        await self.session.commit()
        return [_folder_out(f) for f in await self._folders(ref.id)]

    async def update_folder(self, actor: Actor, name: str, folder_id: UUID, patch: FolderPatch) -> FolderOut:
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        folder = await self._folder(ref, folder_id)
        extensions = (
            domain.normalize_extensions(patch.allowed_extensions) if patch.allowed_extensions is not None else None
        )
        self.repo.update_folder(folder, patch.description, extensions, patch.is_open)
        self.activity.record(actor, ref.id, "update_folder", "structure", f"{folder.path or '(root)'}/")
        await self.session.commit()
        return _folder_out(folder)

    async def delete_folder(self, actor: Actor, name: str, folder_id: UUID) -> None:
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        folder = await self._folder(ref, folder_id)
        if folder.path == "":
            raise Conflict("The project root cannot be removed.", fix="Remove the folders below it instead.")
        children = [f for f in await self._folders(ref.id) if f.path.startswith(folder.path + "/")]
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

    async def delete_project(self, actor: Actor, name: str, confirm: str) -> None:
        """Owner decision 2026-12-17 (ADR 0010): an owner, on the web, with the name typed again; a hard delete of
        the project's rows. Blobs stay on the disk and the remote until a clean-up plan (shared in a workspace)."""
        ref = await self.require(actor, name, Permission.DELETE_PROJECT)
        require_web_session(actor, "Deleting a project")
        if confirm != ref.name:
            raise InvalidInput(
                "The confirmation does not match the project name.",
                fix=f"Type the project name {ref.name!r} exactly to confirm the delete.",
            )
        await self.repo.delete_project(ref.id)
        self.activity.record(
            actor, None, "delete_project", "structure", f"{ref.name} deleted with its files, builds and runs"
        )
        await self.session.commit()

    # ---- helpers --------------------------------------------------------------------------------
    def _new_folder(
        self, ref: ProjectRef, actor: Actor, path: str, data: FolderIn, existing: dict[str, Folder]
    ) -> Folder:
        if path in existing:
            raise Conflict.of(PROJECTS.problem("folder_exists", path, folder=path, folder_id=existing[path].id))
        if domain.parent_of(path) not in existing:
            raise Conflict(
                f"Folder {domain.parent_of(path)}/ does not exist; folders are created one level at a time.",
                fix=f"Create {domain.parent_of(path)}/ first.",
            )
        extensions = domain.normalize_extensions(data.allowed_extensions)
        folder = self.repo.add_folder(ref.id, path, data.description, extensions, data.is_open, actor.label)
        existing[path] = folder
        return folder

    async def _folders(self, project_id: UUID) -> list[Folder]:
        return await self.repo.folders(project_id)

    async def _folder(self, ref: ProjectRef, folder_id: UUID) -> Folder:
        folder = await self.repo.folder(folder_id)
        if folder is None or folder.project_id != ref.id:
            raise NotFound.of(PROJECTS.problem("folder_not_found", str(folder_id), project=ref.name))
        return folder


def _project_out(project: Project, role: Role, actor: Actor) -> ProjectOut:
    return ProjectOut(
        name=project.name,
        description=project.description,
        role=role.value,
        permissions=domain.permissions_for(role, actor.via_device),
        created_by=project.created_by,
        created_at=project.created_at,
    )


def _folder_out(folder: Folder) -> FolderOut:
    return FolderOut(
        id=folder.id,
        path=folder.path,
        description=folder.description,
        allowed_extensions=list(folder.allowed_extensions or []),
        is_open=folder.is_open,
        created_by=folder.created_by,
        created_at=folder.created_at,
    )
