"""Project use cases: projects, their settings, and the access check every module uses.

The users of a project and their roles: `project_users.py`; its folders: `folders_service.py`."""

from dataclasses import replace
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.projects import domain
from app.modules.projects.domain import Permission, Role
from app.modules.projects.models import Project
from app.modules.projects.problems import PROJECTS
from app.modules.projects.repository import ProjectsRepository
from app.modules.projects.schemas import ProjectInfo, ProjectOut, ProjectRef, ProjectSettingsIn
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
        return ProjectRef(project.id, project.workspace_id, project.name, role, project.push_creates_folders)

    async def lock(self, project_id: UUID) -> None:
        """Row lock on the project until the transaction ends (serializes revision and run numbering).

        FOR NO KEY UPDATE, so inserts elsewhere that reference the project (foreign-key checks take KEY SHARE)
        are not blocked, including the refusal activity written in its own transaction."""
        await self.repo.lock(project_id)

    async def lock_current(self, ref: ProjectRef) -> ProjectRef:
        """`lock`, then the project's setting as it is under the lock: a decision on folder creation never uses
        the value `require` read before a long staging or a wait on the lock."""
        project = await self.repo.lock(ref.id)
        if project is None:  # deleted meanwhile
            raise NotFound.of(PROJECTS.problem("project_not_visible", ref.name, name=ref.name, user="you"))
        return replace(ref, push_creates_folders=project.push_creates_folders)

    async def take_run_number(self, project_id: UUID, newest: int) -> int:
        """The next run number of the project, never given before (ADR 0025), in the caller's transaction, which holds
        the project lock. `newest` is the newest run stored: code from before the counter may have written it."""
        project = await self.repo.lock(project_id)
        if project is None:  # deleted meanwhile
            raise NotFound("The project was deleted while the run was sent.", fix="Use a project list_projects shows.")
        project.last_run_number = max(project.last_run_number, newest) + 1
        return project.last_run_number

    # ---- projects -------------------------------------------------------------------------------
    async def create(self, actor: Actor, name: str, description: str, push_creates_folders: bool = True) -> ProjectOut:
        """Any user may; whoever creates a project is its owner (FR-1)."""
        domain.validate_project_name(name)

        async def write() -> Project:
            row = await self.repo.add(actor.workspace_id, name, description, actor.label, push_creates_folders)
            await self.repo.insert_user(row.id, actor.user_id, Role.OWNER)
            self.activity.record(actor, row.id, "create_project", "project", f"created {name}")
            return row

        taken = await self.repo.by_name(actor.workspace_id, name) is not None
        project = None if taken else await write_or_conflict(self.session, write)
        if project is None:  # also when a parallel request created it first
            raise Conflict(f"A project named {name} exists already.", fix="Choose another name, or open that project.")
        return _project_out(project, Role.OWNER, actor)

    async def update_settings(self, actor: Actor, name: str, data: ProjectSettingsIn) -> ProjectOut:
        """Project owners, from a device or the web (D5.6); the same value again changes and records nothing."""
        ref = await self.require(actor, name, Permission.MANAGE_STRUCTURE)
        project = await self.repo.lock(ref.id)  # the row as it is under the lock, not the one `require` loaded
        if project is None:  # deleted meanwhile
            raise NotFound.of(PROJECTS.problem("project_not_visible", name, name=name, user=actor.name))
        if project.push_creates_folders != data.push_creates_folders:
            project.push_creates_folders = data.push_creates_folders
            state = "on" if data.push_creates_folders else "off"
            self.activity.record(actor, ref.id, "update_project", "project", f"pushes create folders: {state}")
        await self.session.commit()
        return _project_out(project, ref.role, actor)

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


def _project_out(project: Project, role: Role, actor: Actor) -> ProjectOut:
    return ProjectOut(
        name=project.name,
        description=project.description,
        role=role.value,
        permissions=domain.permissions_for(role, actor.via_device),
        push_creates_folders=project.push_creates_folders,
        created_by=project.created_by,
        created_at=project.created_at,
    )
