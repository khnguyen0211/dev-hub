"""Queries and rows of the projects module (ADR 0007): projects, the users' roles, folders.

Project lookups are scoped by workspace; role and folder queries take a project id already checked by
`ProjectsService.require`. The repository never authorizes.
"""

from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import insert_or_conflict
from app.modules.projects.models import Folder, Project, ProjectMember
from app.shared.names import name_key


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

    async def by_ids(self, ids: list[UUID]) -> list[Project]:
        if not ids:
            return []
        return list((await self.session.scalars(select(Project).where(Project.id.in_(ids)))).all())

    async def of_user(self, user_id: UUID) -> list[tuple[Project, str]]:
        query = (
            select(Project, ProjectMember.role)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(ProjectMember.user_id == user_id)
            .order_by(Project.name)
        )
        return [(p, r) for p, r in (await self.session.execute(query)).all()]

    async def add(
        self, workspace_id: UUID, name: str, description: str, created_by: str, push_creates_folders: bool = True
    ) -> Project:
        """A new project, then its root folder (flushed in between: no relationship orders the inserts)."""
        project = Project(
            workspace_id=workspace_id,
            name=name,
            description=description,
            created_by=created_by,
            push_creates_folders=push_creates_folders,
        )
        self.session.add(project)
        await self.session.flush()
        self.session.add(
            Folder(project_id=project.id, path="", path_key="", description="Project root", created_by=created_by)
        )
        return project

    async def lock(self, project_id: UUID) -> Project | None:
        """FOR NO KEY UPDATE on the project row until the transaction ends: inserts that reference the project
        (foreign-key checks take KEY SHARE) are not blocked. Answers the row as it is under the lock
        (`populate_existing`: an object loaded earlier in the session is refreshed, never served from the cache)."""
        query = (
            select(Project)
            .where(Project.id == project_id)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(query)

    # ---- users of a project ---------------------------------------------------------------------
    async def role_of(self, project_id: UUID, user_id: UUID) -> str | None:
        query = select(ProjectMember.role).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
        return await self.session.scalar(query)

    async def roles(self, project_id: UUID) -> dict[UUID, str]:
        """user id → role, for everyone with a role in the project."""
        query = select(ProjectMember.user_id, ProjectMember.role).where(ProjectMember.project_id == project_id)
        return {user_id: role for user_id, role in (await self.session.execute(query)).all()}

    async def user_counts(self, project_ids: list[UUID]) -> dict[UUID, int]:
        if not project_ids:
            return {}
        query = (
            select(ProjectMember.project_id, func.count())
            .where(ProjectMember.project_id.in_(project_ids))
            .group_by(ProjectMember.project_id)
        )
        return {project_id: count for project_id, count in (await self.session.execute(query)).all()}

    async def insert_user(self, project_id: UUID, user_id: UUID, role: str) -> bool:
        """In the caller's transaction: gives the user a role; False when they have one already (it stays)."""

        async def write() -> bool:
            self.session.add(ProjectMember(project_id=project_id, user_id=user_id, role=role))
            await self.session.flush()
            return True

        return bool(await insert_or_conflict(self.session, write))

    async def set_role(self, project_id: UUID, user_id: UUID, role: str) -> None:
        await self.session.execute(
            update(ProjectMember)
            .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
            .values(role=role)
        )

    async def remove_user(self, project_id: UUID, user_id: UUID) -> None:
        await self.session.execute(
            delete(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        )

    # ---- folders --------------------------------------------------------------------------------
    async def folders(self, project_id: UUID) -> list[Folder]:
        query = select(Folder).where(Folder.project_id == project_id).order_by(Folder.path)
        return list((await self.session.scalars(query)).all())

    async def folder(self, folder_id: UUID) -> Folder | None:
        return await self.session.get(Folder, folder_id)

    async def folders_created_in(self, project_id: UUID, revision: int) -> list[str]:
        # Code-point order (COLLATE "C"), the order plan_push answers: parents first, the same on every server locale.
        query = (
            select(Folder.path)
            .where(Folder.project_id == project_id, Folder.created_revision == revision)
            .order_by(Folder.path.collate("C"))
        )
        return list((await self.session.scalars(query)).all())

    def add_folder(
        self,
        project_id: UUID,
        path: str,
        description: str,
        allowed_extensions: list[str],
        is_open: bool,
        created_by: str,
        created_revision: int | None = None,
    ) -> Folder:
        folder = Folder(
            project_id=project_id,
            path=path,
            path_key=name_key(path),
            description=description,
            allowed_extensions=allowed_extensions,
            is_open=is_open,
            created_revision=created_revision,
            created_by=created_by,
        )
        self.session.add(folder)
        return folder

    async def insert_folder(
        self, project_id: UUID, path: str, allowed_extensions: list[str], created_by: str, created_revision: int
    ) -> Folder:
        """A folder a push creates, flushed so its id is known for the push's file versions."""
        folder = self.add_folder(project_id, path, "", allowed_extensions, False, created_by, created_revision)
        await self.session.flush()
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
        """One statement: the database cascades to roles, invitations, folders, revisions, file versions, builds, runs
        and the project's activity (ON DELETE CASCADE). Stored blobs are not rows of the project and stay."""
        await self.session.execute(delete(Project).where(Project.id == project_id))
