"""Queries of the files module. Callers pass a project id already checked by ProjectsService.require."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.files.models import FileVersion, Revision


class FilesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def newest_revision(self, project_id: UUID) -> int:
        number = await self.session.scalar(select(func.max(Revision.number)).where(Revision.project_id == project_id))
        return number or 0

    async def revision_by_key(self, project_id: UUID, client_key: str) -> Revision | None:
        return await self.session.scalar(
            select(Revision).where(Revision.project_id == project_id, Revision.client_key == client_key)
        )

    async def versions_of_revision(self, revision_id: UUID) -> list[FileVersion]:
        return list(
            (
                await self.session.scalars(
                    select(FileVersion).where(FileVersion.revision_id == revision_id).order_by(FileVersion.path)
                )
            ).all()
        )

    async def newest_versions(self, project_id: UUID, paths: list[str]) -> dict[str, FileVersion]:
        """The newest version (live or deletion) of each given path."""
        if not paths:
            return {}
        query = (
            select(FileVersion)
            .where(FileVersion.project_id == project_id, FileVersion.path.in_(paths))
            .order_by(FileVersion.path, FileVersion.version.desc())
            .ext(distinct_on(FileVersion.path))
        )
        return {v.path: v for v in await self.session.scalars(query)}

    def _as_of(self, project_id: UUID, revision: int):  # type: ignore[no-untyped-def]
        """Subquery: the newest version of every path at `revision` (deletions included)."""
        return (
            select(FileVersion)
            .where(FileVersion.project_id == project_id, FileVersion.revision_number <= revision)
            .order_by(FileVersion.path, FileVersion.version.desc())
            .ext(distinct_on(FileVersion.path))
            .subquery()
        )

    async def files_at(
        self, project_id: UUID, revision: int, folder: str | None, after_path: str | None, limit: int
    ) -> list[tuple[FileVersion, str]]:
        """Live files at `revision`, each with the label of the actor who pushed that version."""
        snap = self._as_of(project_id, revision)
        query = (
            select(FileVersion, Revision.actor_label)
            .join(snap, snap.c.id == FileVersion.id)
            .join(Revision, Revision.id == FileVersion.revision_id)
            .where(snap.c.sha256.is_not(None))
        )
        if folder:
            query = query.where(FileVersion.path.startswith(folder.rstrip("/") + "/", autoescape=True))
        if after_path:
            query = query.where(FileVersion.path > after_path)
        rows = await self.session.execute(query.order_by(FileVersion.path).limit(limit))
        return [(v, a) for v, a in rows.all()]

    async def count_at(self, project_id: UUID, revision: int) -> int:
        snap = self._as_of(project_id, revision)
        return await self.session.scalar(select(func.count()).select_from(snap).where(snap.c.sha256.is_not(None))) or 0

    async def file_at(self, project_id: UUID, path: str, revision: int) -> FileVersion | None:
        return await self.session.scalar(
            select(FileVersion)
            .where(
                FileVersion.project_id == project_id, FileVersion.path == path, FileVersion.revision_number <= revision
            )
            .order_by(FileVersion.version.desc())
            .limit(1)
        )

    async def file_version(self, project_id: UUID, path: str, version: int) -> FileVersion | None:
        return await self.session.scalar(
            select(FileVersion).where(
                FileVersion.project_id == project_id, FileVersion.path == path, FileVersion.version == version
            )
        )

    async def history(self, project_id: UUID, path: str) -> list[tuple[FileVersion, str]]:
        rows = await self.session.execute(
            select(FileVersion, Revision.actor_label)
            .join(Revision, Revision.id == FileVersion.revision_id)
            .where(FileVersion.project_id == project_id, FileVersion.path == path)
            .order_by(FileVersion.version.desc())
        )
        return [(v, a) for v, a in rows.all()]

    async def search(self, project_id: UUID, revision: int, query: str, limit: int) -> list[FileVersion]:
        snap = self._as_of(project_id, revision)
        tsquery = func.websearch_to_tsquery("simple", query)
        stmt = (
            select(FileVersion)
            .join(snap, snap.c.id == FileVersion.id)
            .where(snap.c.sha256.is_not(None), FileVersion.search.bool_op("@@")(tsquery))
            .order_by(func.ts_rank(FileVersion.search, tsquery).desc(), FileVersion.path)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def revisions(self, project_id: UUID, before: int | None, limit: int) -> list[tuple[Revision, int]]:
        count = (
            select(func.count(FileVersion.id))
            .where(FileVersion.revision_id == Revision.id)
            .correlate(Revision)
            .scalar_subquery()
        )
        query = select(Revision, count).where(Revision.project_id == project_id)
        if before is not None:
            query = query.where(Revision.number < before)
        rows = await self.session.execute(query.order_by(Revision.number.desc()).limit(limit))
        return [(r, c) for r, c in rows.all()]

    async def revision(self, project_id: UUID, number: int) -> Revision | None:
        return await self.session.scalar(
            select(Revision).where(Revision.project_id == project_id, Revision.number == number)
        )
