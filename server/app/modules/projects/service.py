"""Project use cases: projects, members, the owner's folder structure, and the access check every module uses."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.identity.service import IdentityService
from app.modules.projects import domain
from app.modules.projects.domain import Permission, Role
from app.modules.projects.models import Folder, Project, ProjectMember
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
from app.shared.errors import Conflict, Forbidden, NotFound


class ProjectsService:
    def __init__(self, session: AsyncSession, identity: IdentityService, activity: ActivityService) -> None:
        self.session = session
        self.identity = identity
        self.activity = activity

    # ---- access ---------------------------------------------------------------------------------
    async def require(self, actor: Actor, name: str, permission: Permission = Permission.READ) -> ProjectRef:
        """The project with the caller's role, or NotFound when it is not visible, Forbidden when not allowed."""
        project = await self.session.scalar(
            select(Project).where(Project.workspace_id == actor.workspace_id, Project.name == name)
        )
        role = await self._role(actor, project) if project else None
        if project is None or role is None:
            raise NotFound(f"No project named {name!r} is visible to {actor.label}; list_projects shows yours.")
        if not domain.allows(role, permission):
            raise Forbidden(f"{actor.label} is {role} of {name}; {permission} needs the project owner.")
        return ProjectRef(project.id, project.workspace_id, project.name, role)

    async def _role(self, actor: Actor, project: Project) -> Role | None:
        if isinstance(actor, OwnerUser):
            return Role.OWNER
        role = await self.session.scalar(
            select(ProjectMember.role).where(
                ProjectMember.project_id == project.id, ProjectMember.machine_id == actor.machine_id
            )
        )
        return Role(role) if role else None

    async def lock(self, project_id: UUID) -> None:
        """Row lock on the project until the transaction ends (serializes revision and run numbering).

        FOR NO KEY UPDATE, so inserts elsewhere that reference the project (foreign-key checks take KEY SHARE)
        are not blocked, including the refusal activity written in its own transaction."""
        await self.session.execute(select(Project.id).where(Project.id == project_id).with_for_update(key_share=True))

    # ---- projects -------------------------------------------------------------------------------
    async def create(self, actor: Actor, name: str, description: str) -> ProjectOut:
        domain.validate_project_name(name)
        if isinstance(actor, MachineActor) and actor.workspace_role != "owner":
            raise Forbidden("Only the owner or an owner machine creates projects.")
        if await self.session.scalar(
            select(Project.id).where(Project.workspace_id == actor.workspace_id, Project.name == name)
        ):
            raise Conflict(f"A project named {name} exists already.")
        project = Project(workspace_id=actor.workspace_id, name=name, description=description, created_by=actor.label)
        self.session.add(project)
        await self.session.flush()
        self.session.add(Folder(project_id=project.id, path="", description="Project root", created_by=actor.label))
        if isinstance(actor, MachineActor):
            self.session.add(ProjectMember(project_id=project.id, machine_id=actor.machine_id, role=Role.OWNER))
        self.activity.record(actor, project.id, "create_project", "project", f"created {name}")
        await self.session.commit()
        return _project_out(project, Role.OWNER)

    async def list_visible(self, actor: Actor) -> list[ProjectOut]:
        query = select(Project).where(Project.workspace_id == actor.workspace_id).order_by(Project.name)
        if isinstance(actor, MachineActor):
            joined = (
                select(Project, ProjectMember.role)
                .join(ProjectMember, ProjectMember.project_id == Project.id)
                .where(Project.workspace_id == actor.workspace_id, ProjectMember.machine_id == actor.machine_id)
                .order_by(Project.name)
            )
            return [_project_out(p, Role(r)) for p, r in (await self.session.execute(joined)).all()]
        return [_project_out(p, Role.OWNER) for p in (await self.session.scalars(query)).all()]

    async def get(self, actor: Actor, name: str) -> ProjectOut:
        ref = await self.require(actor, name)
        project = await self.session.get(Project, ref.id)
        return _project_out(project, ref.role)  # type: ignore[arg-type]

    # ---- members --------------------------------------------------------------------------------
    async def members(self, actor: Actor, name: str) -> list[MemberOut]:
        ref = await self.require(actor, name)
        rows = (await self.session.scalars(select(ProjectMember).where(ProjectMember.project_id == ref.id))).all()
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
        member = await self.session.get(ProjectMember, (ref.id, machine_id))
        if member:
            member.role = role
        else:
            self.session.add(ProjectMember(project_id=ref.id, machine_id=machine_id, role=role))
        self.activity.record(actor, ref.id, "set_member", "project", f"{machine.name} is {role}")
        await self.session.commit()
        return await self.members(actor, name)

    async def remove_member(self, actor: Actor, name: str, machine_id: UUID) -> list[MemberOut]:
        ref = await self.require(actor, name, Permission.MANAGE_MEMBERS)
        machine = await self.identity.machine_in_workspace(ref.workspace_id, machine_id)
        await self.session.execute(
            delete(ProjectMember).where(ProjectMember.project_id == ref.id, ProjectMember.machine_id == machine_id)
        )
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
        if patch.description is not None:
            folder.description = patch.description
        if patch.allowed_extensions is not None:
            folder.allowed_extensions = domain.normalize_extensions(patch.allowed_extensions)
        if patch.is_open is not None:
            folder.is_open = patch.is_open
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
        try:
            await self.session.delete(folder)
            self.activity.record(actor, ref.id, "delete_folder", "structure", f"{folder.path}/")
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise Conflict(f"{folder.path}/ has file history and cannot be removed.") from exc

    # ---- helpers --------------------------------------------------------------------------------
    def _new_folder(
        self, ref: ProjectRef, actor: Actor, path: str, data: FolderIn, existing: dict[str, Folder]
    ) -> Folder:
        if path in existing:
            raise Conflict(f"Folder {path}/ exists already.")
        if domain.parent_of(path) not in existing:
            raise Conflict(f"Create {domain.parent_of(path)}/ first; folders are created one level at a time.")
        folder = Folder(
            project_id=ref.id,
            path=path,
            description=data.description,
            allowed_extensions=domain.normalize_extensions(data.allowed_extensions),
            is_open=data.is_open,
            created_by=actor.label,
        )
        self.session.add(folder)
        existing[path] = folder
        return folder

    async def _folders(self, project_id: UUID) -> list[Folder]:
        return list(
            (
                await self.session.scalars(select(Folder).where(Folder.project_id == project_id).order_by(Folder.path))
            ).all()
        )

    async def _folder(self, ref: ProjectRef, folder_id: UUID) -> Folder:
        folder = await self.session.get(Folder, folder_id)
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
