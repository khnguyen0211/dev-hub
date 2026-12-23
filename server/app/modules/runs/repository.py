"""Queries and rows of the runs module (ADR 0007). Callers pass a project id already checked."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete as sa_delete
from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.runs.models import Run, RunFile, RunPull


@dataclass(frozen=True, slots=True)
class NewRunFile:
    name: str
    sha256: str
    size: int
    content_type: str
    is_text: bool
    line_count: int | None
    error_count: int
    kind: str = "binary"  # ContentKind of shared/content_kind.py


@dataclass(frozen=True, slots=True)
class NewRun:
    project_id: UUID
    number: int
    name: str
    build_id: UUID | None
    status: str
    summary: str
    environment: dict[str, str]
    error_count: int
    actor_label: str
    user_id: UUID
    device_id: UUID | None
    client_key: str


@dataclass(frozen=True, slots=True)
class RunFilter:
    build_id: UUID | None = None
    has_errors: bool | None = None
    not_pulled: bool = False
    before_number: int | None = None


class RunsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def by_key(self, project_id: UUID, client_key: str) -> Run | None:
        return await self.session.scalar(select(Run).where(Run.project_id == project_id, Run.client_key == client_key))

    async def by_number(self, project_id: UUID, number: int) -> Run | None:
        return await self.session.scalar(select(Run).where(Run.project_id == project_id, Run.number == number))

    async def newest_number(self, project_id: UUID) -> int:
        return await self.session.scalar(select(func.max(Run.number)).where(Run.project_id == project_id)) or 0

    async def count(self, project_id: UUID) -> int:
        return await self.session.scalar(select(func.count(Run.id)).where(Run.project_id == project_id)) or 0

    async def page(self, project_id: UUID, where: RunFilter, limit: int) -> list[Run]:
        """Newest first, at most `limit` runs matching the filter."""
        query = select(Run).where(Run.project_id == project_id)
        if where.build_id is not None:
            query = query.where(Run.build_id == where.build_id)
        if where.has_errors is not None:
            query = query.where((Run.error_count > 0) if where.has_errors else (Run.error_count == 0))
        if where.not_pulled:
            query = query.where(~exists().where(RunPull.run_id == Run.id))
        if where.before_number is not None:
            query = query.where(Run.number < where.before_number)
        return list((await self.session.scalars(query.order_by(Run.number.desc()).limit(limit))).all())

    async def stats_by_build(self, project_id: UUID) -> dict[UUID, tuple[int, int, int]]:
        """Per build id: (runs, error lines, failed runs)."""
        rows = await self.session.execute(
            select(
                Run.build_id,
                func.count(Run.id),
                func.coalesce(func.sum(Run.error_count), 0),
                func.count(Run.id).filter(Run.status == "fail"),
            )
            .where(Run.project_id == project_id, Run.build_id.is_not(None))
            .group_by(Run.build_id)
        )
        return {b: (int(c), int(e), int(f)) for b, c, e, f in rows.all() if b is not None}

    async def add(self, run: NewRun, files: list[NewRunFile]) -> Run:
        """Inserts the run, then its files (flushed: the models declare no relationship, so the unit of work
        does not order the inserts by foreign key). Raises IntegrityError on a duplicate number or key."""
        row = Run(
            project_id=run.project_id,
            number=run.number,
            name=run.name,
            build_id=run.build_id,
            status=run.status,
            summary=run.summary,
            environment=run.environment,
            error_count=run.error_count,
            actor_label=run.actor_label,
            user_id=run.user_id,
            device_id=run.device_id,
            client_key=run.client_key,
        )
        self.session.add(row)
        await self.session.flush()
        self.session.add_all(
            RunFile(
                run_id=row.id,
                name=f.name,
                sha256=f.sha256,
                size=f.size,
                content_type=f.content_type,
                kind=f.kind,
                is_text=f.is_text,
                line_count=f.line_count,
                error_count=f.error_count,
            )
            for f in files
        )
        return row

    async def delete(self, run: Run) -> None:
        """Removes the run; its files and pulls go with it (ON DELETE CASCADE)."""
        await self.session.execute(sa_delete(Run).where(Run.id == run.id))

    async def files_by_run(self, run_ids: Collection[UUID]) -> dict[UUID, list[RunFile]]:
        """The files of many runs in one statement, by name within each."""
        found: dict[UUID, list[RunFile]] = {run_id: [] for run_id in run_ids}
        if found:
            query = select(RunFile).where(RunFile.run_id.in_(found)).order_by(RunFile.name)
            for file in await self.session.scalars(query):
                found[file.run_id].append(file)
        return found

    async def files_of(self, run_id: UUID) -> list[RunFile]:
        query = select(RunFile).where(RunFile.run_id == run_id).order_by(RunFile.name)
        return list((await self.session.scalars(query)).all())

    async def file(self, run_id: UUID, name: str) -> RunFile | None:
        return await self.session.scalar(select(RunFile).where(RunFile.run_id == run_id, RunFile.name == name))

    async def mark_pulled(self, run_id: UUID, device_id: UUID, at: datetime) -> None:
        """ON CONFLICT: two parallel reads by the same device must not fail on the primary key."""
        await self.session.execute(
            pg_insert(RunPull)
            .values(run_id=run_id, device_id=device_id, pulled_at=at)
            .on_conflict_do_nothing(index_elements=["run_id", "device_id"])
        )

    async def pulls_by_run(self, run_ids: Collection[UUID]) -> dict[UUID, list[UUID]]:
        """The devices that pulled each run."""
        found: dict[UUID, list[UUID]] = {run_id: [] for run_id in run_ids}
        if found:
            rows = await self.session.execute(
                select(RunPull.run_id, RunPull.device_id).where(RunPull.run_id.in_(found))
            )
            for run_id, device_id in rows.all():
                found[run_id].append(device_id)
        return found
