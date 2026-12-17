"""Project use cases: projects, members, the owner's folder structure, and the access check every module uses."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import FOREIGN_KEY_VIOLATION, commit_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.identity.service import IdentityService
from app.modules.projects import domain
from app.modules.projects.domain import Permission, Role
from app.modules.projects.models import Folder, Project
from app.modules.projects.repository import ProjectsRepository
from app.modules.projects.schemas import (
    FolderIn,
    FolderOut,
    FolderPatch,
    MemberOut,
    ProjectOut,
    ProjectRef,
    StructureIn,
)
from app.shared.actor import Actor, MachineActor, OwnerUser
from app.shared.errors import Conflict, Forbidden, InvalidInput, NotFound


class ProjectsService:
    def __init__(self, session: AsyncSession, identity: IdentityService, activity: ActivityService) -> None:
        self.session = session
        self.identity = identity
        self.activity = activity
        self.repo = ProjectsRepository(session)

    # ---- access ---------------------------------------------------------------------------------
    async def require(self, actor: Actor, name: str, permission: Permission = Permission.READ) -> ProjectRef:
        """The project with the caller's role, or NotFound when it is not visible, Forbidden when not allowed."""
        project = await self.repo.by_name(actor.workspace_id, name)
        role = await self._role(actor, project) if project else None
        if project is None or role is None:
            raise NotFound(f"No project named {name!r} is visible to {actor.label}; list_projects shows yours.")
        if not domain.allows(role, permission):
            raise Forbidden(f"{actor.label} is {role} of {name}; {permission} needs the project owner.")
        return ProjectRef(project.id, project.workspace_id, project.name, role)

    async def _role(self, actor: Actor, project: Project) -> Role | None:
        if isinstance(actor, OwnerUser):
            return Role.OWNER
        role = await self.repo.role_of(project.id, actor.machine_id)
        return Role(role) if role else None

    async def lock(self, project_id: UUID) -> None:
        """Row lock on the project until the transaction ends (serializes revision and run numbering).

        FOR NO KEY UPDATE, so inserts elsewhere that reference the project (foreign-key checks take KEY SHARE)
        are not blocked, including the refusal activity written in its own transaction."""
        await self.repo.lock(project_id)

    # ---- projects -------------------------------------------------------------------------------
    async def create(self, actor: Actor, name: str, description: str) -> ProjectOut:
        domain.validate_project_name(name)
        if isinstance(actor, MachineActor) and actor.workspace_role != "owner":
            raise Forbidden("Only the owner or an owner machine creates projects.")
        if await self.repo.by_name(actor.workspace_id, name) is not None:
            raise Conflict(f"A project named {name} exists already.")
        project = await self.repo.add(actor.workspace_id, name, description, actor.label)
        if isinstance(actor, MachineActor):
            await self.repo.set_member(project.id, actor.machine_id, Role.OWNER)
        self.activity.record(actor, project.id, "create_project", "project", f"created {name}")
        await self.session.commit()
        return _project_out(project, Role.OWNER)

    async def list_visible(self, actor: Actor) -> list[ProjectOut]:
        if isinstance(actor, MachineActor):
            rows = await self.repo.of_machine(actor.workspace_id, actor.machine_id)
            return [_project_out(p, Role(r)) for p, r in rows]
        return [_project_out(p, Role.OWNER) for p in await self.repo.all_in(actor.workspace_id)]

    async def get(self, actor: Actor, name: str) -> ProjectOut:
        ref = await self.require(actor, name)
        project = await self.repo.by_id(ref.id)
        return _project_out(project, ref.role)  # type: ignore[arg-type]

    # ---- members --------------------------------------------------------------------------------
    async def members(self, actor: Actor, name: str) -> list[MemberOut]:
        ref = await self.require(actor, name)
        rows = await self.repo.members(ref.id)
        machines = await self.identity.machines_by_ids(ref.workspace_id, [r.machine_id for r in rows])
        members = [
            MemberOut(
                machine_id=m.id,
                name=m.name,
                role=r.role,
                workspace_role=m.workspace_role,
                last_seen_at=m.last_seen_at,
                revoked=m.revoked_at is not None,
            )
            for r in rows
            if (m := machines.get(r.machine_id))
        ]
        return sorted(members, key=lambda member: member.name)

    async def set_member(self, actor: Actor, name: str, machine_id: UUID, role: str) -> list[MemberOut]:
        ref = await self.require(actor, name, Permission.MANAGE_MEMBERS)
        machine = await self.identity.machine_in_workspace(ref.workspace_id, machine_id)
        await self.repo.set_member(ref.id, machine_id, role)
        self.activity.record(actor, ref.id, "set_member", "project", f"{machine.name} is {role}")
        await self.session.commit()
        return await self.members(actor, name)

    async def remove_member(self, actor: Actor, name: str, machine_id: UUID) -> list[MemberOut]:
        ref = await self.require(actor, name, Permission.MANAGE_MEMBERS)
        machine = await self.identity.machine_in_workspace(ref.workspace_id, machine_id)
        await self.repo.remove_member(ref.id, machine_id)
        self.activity.record(actor, ref.id, "remove_member", "project", f"removed {machine.name}")
        await self.session.commit()
        return await self.members(actor, name)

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
                    f"{actor.label} is a member; members create folders only inside an open folder. "
                    "Ask the owner to add it."
                )
        folder = self._new_folder(ref, actor, path, data, existing)
        self.activity.record(actor, ref.id, "create_folder", "structure", f"{path}/")
        await self.session.commit()
        return _folder_out(folder)

    async def init_structure(self, actor: Actor, name: str, data: StructureIn) -> list[FolderOut]:
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        existing = {f.path: f for f in await self._folders(ref.id)}
        if set(existing) - {""}:
            raise Conflict(f"{name} already has a structure; add folders one by one instead.")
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
            raise Conflict("The project root cannot be removed.")
        children = [f for f in await self._folders(ref.id) if f.path.startswith(folder.path + "/")]
        if children:
            raise Conflict(f"{folder.path}/ has sub-folders; remove them first.")
        path = folder.path
        await self.repo.delete_folder(folder)
        self.activity.record(actor, ref.id, "delete_folder", "structure", f"{path}/")
        if not await commit_or_conflict(self.session, (FOREIGN_KEY_VIOLATION,)):  # file versions point at it
            raise Conflict(f"{path}/ has file history and cannot be removed.")

    async def delete_project(self, actor: Actor, name: str, confirm: str) -> None:
        """Owner decision 2026-12-17: only the owner person, on the web, with the name typed again; a hard delete
        of the project's rows. Blobs stay on the disk and the remote until a clean-up plan (shared in a workspace)."""
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        if not isinstance(actor, OwnerUser):
            raise Forbidden("Only the owner deletes a project, in the web app; a machine cannot.")
        if confirm != ref.name:
            raise InvalidInput(f"Type the project name {ref.name!r} exactly to confirm the delete.")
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
            raise Conflict(f"Folder {path}/ exists already.")
        if domain.parent_of(path) not in existing:
            raise Conflict(f"Create {domain.parent_of(path)}/ first; folders are created one level at a time.")
        extensions = domain.normalize_extensions(data.allowed_extensions)
        folder = self.repo.add_folder(ref.id, path, data.description, extensions, data.is_open, actor.label)
        existing[path] = folder
        return folder

    async def _folders(self, project_id: UUID) -> list[Folder]:
        return await self.repo.folders(project_id)

    async def _folder(self, ref: ProjectRef, folder_id: UUID) -> Folder:
        folder = await self.repo.folder(folder_id)
        if folder is None or folder.project_id != ref.id:
            raise NotFound("No such folder in this project.")
        return folder


def _project_out(project: Project, role: Role) -> ProjectOut:
    return ProjectOut(
        name=project.name,
        description=project.description,
        role=role.value,
        permissions=sorted(p.value for p in domain.ROLE_PERMISSIONS[role]),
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
