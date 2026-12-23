"""Queries and rows of the builds module (ADR 0007). Callers pass a project id already checked."""

from collections.abc import Collection
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import delete as sa_delete
from sqlalchemy import func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.builds.models import Build, BuildFile


@dataclass(frozen=True, slots=True)
class NewBuildFile:
    name: str
    sha256: str
    size: int
    content_type: str
    kind: str = "binary"  # ContentKind of shared/content_kind.py
    line_count: int | None = None  # text files only


@dataclass(frozen=True, slots=True)
class NewBuild:
    project_id: UUID
    version: str
    git_commit: str | None
    notes: str | None
    revision_number: int
    actor_label: str
    user_id: UUID
    device_id: UUID | None
    client_key: str


class BuildsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def by_key(self, project_id: UUID, client_key: str) -> Build | None:
        return await self.session.scalar(
            select(Build).where(Build.project_id == project_id, Build.client_key == client_key)
        )

    async def by_version(self, project_id: UUID, version: str) -> Build | None:
        return await self.session.scalar(select(Build).where(Build.project_id == project_id, Build.version == version))

    async def newest(self, project_id: UUID, limit: int, before: Build | None = None) -> list[Build]:
        """Newest first, at most `limit`, only those published before `before`; the id orders builds of one instant."""
        query = select(Build).where(Build.project_id == project_id)
        if before is not None:
            query = query.where(tuple_(Build.created_at, Build.id) < (before.created_at, before.id))
        query = query.order_by(Build.created_at.desc(), Build.id.desc()).limit(limit)
        return list((await self.session.scalars(query)).all())

    async def by_ids(self, ids: set[UUID]) -> dict[UUID, Build]:
        if not ids:
            return {}
        return {b.id: b for b in await self.session.scalars(select(Build).where(Build.id.in_(ids)))}

    async def count(self, project_id: UUID) -> int:
        return await self.session.scalar(select(func.count(Build.id)).where(Build.project_id == project_id)) or 0

    async def files_by_build(self, build_ids: Collection[UUID]) -> dict[UUID, list[BuildFile]]:
        """The files of many builds in one statement, by name within each."""
        found: dict[UUID, list[BuildFile]] = {build_id: [] for build_id in build_ids}
        if found:
            query = select(BuildFile).where(BuildFile.build_id.in_(found)).order_by(BuildFile.name)
            for file in await self.session.scalars(query):
                found[file.build_id].append(file)
        return found

    async def files_of(self, build_id: UUID) -> list[BuildFile]:
        query = select(BuildFile).where(BuildFile.build_id == build_id).order_by(BuildFile.name)
        return list((await self.session.scalars(query)).all())

    async def file(self, build_id: UUID, name: str) -> BuildFile | None:
        return await self.session.scalar(
            select(BuildFile).where(BuildFile.build_id == build_id, BuildFile.name == name)
        )

    async def add(self, build: NewBuild, files: list[NewBuildFile]) -> Build:
        """Inserts the build, then its files (flushed: the models declare no relationship, so the unit of work
        does not order the inserts by foreign key). Raises IntegrityError on a duplicate version or key."""
        row = Build(
            project_id=build.project_id,
            version=build.version,
            git_commit=build.git_commit,
            notes=build.notes,
            revision_number=build.revision_number,
            actor_label=build.actor_label,
            user_id=build.user_id,
            device_id=build.device_id,
            client_key=build.client_key,
        )
        self.session.add(row)
        await self.session.flush()
        self.session.add_all(
            BuildFile(
                build_id=row.id,
                name=f.name,
                sha256=f.sha256,
                size=f.size,
                content_type=f.content_type,
                kind=f.kind,
                line_count=f.line_count,
            )
            for f in files
        )
        return row

    @staticmethod
    def set_measure(file: BuildFile, kind: str, line_count: int | None) -> None:
        """The kind and line count measured from a file stored before plan 005 (the migration guessed its kind)."""
        file.kind = kind
        file.line_count = line_count

    async def delete(self, build: Build) -> None:
        """Removes the build; its files go with it (ON DELETE CASCADE) and its runs keep their record, unlinked."""
        await self.session.execute(sa_delete(Build).where(Build.id == build.id))

    @staticmethod
    def set_pinned(build: Build, pinned: bool) -> None:
        build.pinned = pinned
