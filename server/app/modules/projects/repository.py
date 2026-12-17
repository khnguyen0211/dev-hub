"""Queries and rows of the projects module (ADR 0007): projects, members, folders.

Project lookups are scoped by workspace; member and folder queries take a project id already checked by
`ProjectsService.require`. The repository never authorizes.
"""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Folder, Project, ProjectMember


class ProjectsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- projects -------------------------------------------------------------------------------
    async def by_name(self, workspace_id: UUID, name: str) -> Project | None:
        return await self.session.scalar(
            select(Project).where(Project.workspace_id == workspace_id, Project.name == name)
        )

    async def by_id(self, project_id: UUID) -> Project | None:
        return await self.session.get(Project, project_id)

    async def all_in(self, workspace_id: UUID) -> list[Project]:
        query = select(Project).where(Project.workspace_id == workspace_id).order_by(Project.name)
        return list((await self.session.scalars(query)).all())

    async def of_machine(self, workspace_id: UUID, machine_id: UUID) -> list[tuple[Project, str]]:
        query = (
            select(Project, ProjectMember.role)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(Project.workspace_id == workspace_id, ProjectMember.machine_id == machine_id)
            .order_by(Project.name)
        )
        return [(p, r) for p, r in (await self.session.execute(query)).all()]

    async def add(self, workspace_id: UUID, name: str, description: str, created_by: str) -> Project:
        """A new project, then its root folder (flushed in between: no relationship orders the inserts)."""
        project = Project(workspace_id=workspace_id, name=name, description=description, created_by=created_by)
        self.session.add(project)
        await self.session.flush()
        self.session.add(Folder(project_id=project.id, path="", description="Project root", created_by=created_by))
        return project

    async def lock(self, project_id: UUID) -> None:
        """FOR NO KEY UPDATE on the project row until the transaction ends: inserts that reference the project
        (foreign-key checks take KEY SHARE) are not blocked."""
        await self.session.execute(select(Project.id).where(Project.id == project_id).with_for_update(key_share=True))

    # ---- members --------------------------------------------------------------------------------
    async def role_of(self, project_id: UUID, machine_id: UUID | None) -> str | None:
        query = select(ProjectMember.role).where(
            ProjectMember.project_id == project_id, ProjectMember.machine_id == machine_id
        )
        return await self.session.scalar(query)

    async def members(self, project_id: UUID) -> list[ProjectMember]:
        return list(
            (await self.session.scalars(select(ProjectMember).where(ProjectMember.project_id == project_id))).all()
        )

    async def set_member(self, project_id: UUID, machine_id: UUID, role: str) -> None:
        """Adds the machine with `role`, or changes the role of an existing member."""
        member = await self.session.get(ProjectMember, (project_id, machine_id))
        if member is not None:
            member.role = role
        else:
            self.session.add(ProjectMember(project_id=project_id, machine_id=machine_id, role=role))

    async def remove_member(self, project_id: UUID, machine_id: UUID) -> None:
        await self.session.execute(
            delete(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.machine_id == machine_id)
        )

    # ---- folders --------------------------------------------------------------------------------
    async def folders(self, project_id: UUID) -> list[Folder]:
        query = select(Folder).where(Folder.project_id == project_id).order_by(Folder.path)
        return list((await self.session.scalars(query)).all())

    async def folder(self, folder_id: UUID) -> Folder | None:
        return await self.session.get(Folder, folder_id)

    def add_folder(
        self,
        project_id: UUID,
        path: str,
        description: str,
        allowed_extensions: list[str],
        is_open: bool,
        created_by: str,
    ) -> Folder:
        folder = Folder(
            project_id=project_id,
            path=path,
            description=description,
            allowed_extensions=allowed_extensions,
            is_open=is_open,
            created_by=created_by,
        )
        self.session.add(folder)
        return folder

    @staticmethod
    def update_folder(
        folder: Folder, description: str | None, allowed_extensions: list[str] | None, is_open: bool | None
    ) -> None:
        """Changes the given fields; None keeps a field as it is."""
        if description is not None:
            folder.description = description
        if allowed_extensions is not None:
            folder.allowed_extensions = allowed_extensions
        if is_open is not None:
            folder.is_open = is_open

    async def delete_folder(self, folder: Folder) -> None:
        await self.session.delete(folder)

    async def delete_project(self, project_id: UUID) -> None:
        """One statement: the database cascades to members, folders, revisions, file versions, builds, runs and the
        project's activity (ON DELETE CASCADE). Stored blobs are not rows of the project and stay."""
        await self.session.execute(delete(Project).where(Project.id == project_id))
