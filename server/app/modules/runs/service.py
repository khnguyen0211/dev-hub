"""Run use cases: push (linked to a build, error lines counted), list with filters, log slices, download."""

import io
import mimetypes
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.text_files import read_line_slice, scan_text_file
from app.modules.activity.service import ActivityService
from app.modules.builds.service import MAX_FILES, BuildsService, validate_file_name
from app.modules.projects.domain import Permission
from app.modules.projects.service import ProjectsService
from app.modules.runs.models import Run, RunFile, RunPull
from app.modules.runs.schemas import LogLine, LogSliceOut, RunFileOut, RunMeta, RunOut, RunPage
from app.shared.actor import Actor
from app.shared.errors import InvalidInput, NotFound, TooLarge
from app.shared.paging import clamp_limit, decode_cursor, encode_cursor
from app.shared.ports import RawFile

if TYPE_CHECKING:
    from app.services import AppContext

MAX_SLICE = 400


class RunsService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        builds: BuildsService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.builds = builds
        self.activity = activity

    async def push(self, actor: Actor, project: str, meta: RunMeta, uploads: list[tuple[str, BinaryIO]]) -> RunOut:
        ref = await self.projects.require(actor, project, Permission.PUSH_RUN)
        if done := await self._by_key(ref.id, meta.client_key):
            return await self._out(done, ref.workspace_id)
        if len(uploads) > MAX_FILES:
            raise InvalidInput(f"A run has at most {MAX_FILES} files; zip the rest.")
        names = [validate_file_name(n) for n, _ in uploads]
        if len(set(names)) != len(names):
            raise InvalidInput("Two run files have the same name.")
        build_id = await self.builds.build_id(ref, meta.build) if meta.build else None
        # Store and scan the files before taking the project lock, so a 500 MB log does not block other writes
        # (tech design D5.3); an orphan blob from a failed insert is harmless (content-addressed).
        files: list[RunFile] = []
        for name, source in uploads:
            blob = await self.ctx.blobs.put(ref.workspace_id, source, self.ctx.settings.max_run_file_bytes)
            scan = await scan_text_file(self.ctx.blobs.path(ref.workspace_id, blob.sha256))
            files.append(
                RunFile(
                    name=name,
                    sha256=blob.sha256,
                    size=blob.size,
                    content_type=mimetypes.guess_type(name)[0]
                    or ("text/plain" if scan.is_text else "application/octet-stream"),
                    is_text=scan.is_text,
                    line_count=scan.line_count,
                    error_count=scan.error_count,
                )
            )
        await self.projects.lock(ref.id)  # gap-free run numbers
        if done := await self._by_key(ref.id, meta.client_key):  # a retry that waited on the lock
            return await self._out(done, ref.workspace_id)
        number = (await self.session.scalar(select(func.max(Run.number)).where(Run.project_id == ref.id)) or 0) + 1
        errors = sum(f.error_count for f in files)
        run = Run(
            project_id=ref.id,
            number=number,
            name=meta.name,
            build_id=build_id,
            status=meta.status,
            summary=meta.summary,
            environment=meta.environment,
            error_count=errors,
            actor_label=actor.label,
            machine_id=actor.machine_id,
            client_key=meta.client_key,
        )
        self.session.add(run)
        await self.session.flush()
        for file in files:
            file.run_id = run.id
            self.session.add(file)
        self.activity.record(
            actor,
            ref.id,
            "push_run",
            "runs",
            f"#{number} {meta.name} · {meta.build or 'no build'} · {meta.status} · {errors} error lines",
        )
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            if done := await self._by_key(ref.id, meta.client_key):
                return await self._out(done, ref.workspace_id)
            raise
        return await self._out(run, ref.workspace_id)

    async def push_text(self, actor: Actor, project: str, meta: RunMeta, logs: list[tuple[str, str]]) -> RunOut:
        """Push a run with small inline text logs (MCP `push_run`)."""
        limit = self.ctx.settings.mcp_inline_max_bytes
        uploads: list[tuple[str, BinaryIO]] = []
        for name, content in logs:
            data = content.encode("utf-8")
            if len(data) > limit:
                raise TooLarge(f"{name}: inline logs are limited to {limit} bytes; use `devhub push-run` for files.")
            uploads.append((name, io.BytesIO(data)))
        return await self.push(actor, project, meta, uploads)

    async def list_runs(
        self,
        actor: Actor,
        project: str,
        build: str | None,
        has_errors: bool | None,
        not_pulled: bool | None,
        cursor: str | None,
        limit: int | None,
    ) -> RunPage:
        ref = await self.projects.require(actor, project)
        size = clamp_limit(limit)
        query = select(Run).where(Run.project_id == ref.id)
        if build:
            query = query.where(Run.build_id == await self.builds.build_id(ref, build))
        if has_errors is not None:
            query = query.where((Run.error_count > 0) if has_errors else (Run.error_count == 0))
        if not_pulled:
            query = query.where(~exists().where(RunPull.run_id == Run.id))
        before = decode_cursor(cursor)
        if before is not None:
            query = query.where(Run.number < int(before))
        rows = (await self.session.scalars(query.order_by(Run.number.desc()).limit(size + 1))).all()
        runs = [await self._out(r, ref.workspace_id) for r in rows[:size]]
        return RunPage(runs=runs, next_cursor=encode_cursor(rows[size - 1].number) if len(rows) > size else None)

    async def get(self, actor: Actor, project: str, number: int) -> RunOut:
        ref = await self.projects.require(actor, project)
        return await self._out(await self._by_number(ref.id, number), ref.workspace_id)

    async def log_slice(
        self, actor: Actor, project: str, number: int, file: str, from_line: int, limit: int, grep: str | None
    ) -> LogSliceOut:
        ref = await self.projects.require(actor, project)
        run = await self._by_number(ref.id, number)
        found = await self._file(run, file)
        if not found.is_text:
            raise InvalidInput(f"{file} is not a text file; download it with `devhub pull-run {number}`.")
        picked = await read_line_slice(
            self.ctx.blobs.path(ref.workspace_id, found.sha256), from_line, max(1, min(limit, MAX_SLICE)), grep or None
        )
        total = found.line_count or 0
        last = picked[-1][0] if picked else total
        more = last < total and (len(picked) >= min(limit, MAX_SLICE))
        await self._record_pull(actor, run)
        return LogSliceOut(
            run=number,
            file=file,
            total_lines=total,
            from_line=max(from_line, 1),
            grep=grep or None,
            lines=[LogLine(n=n, text=t) for n, t in picked],
            next_from_line=last + 1 if more else None,
            pushed_by=run.actor_label,
            pushed_at=run.created_at,
        )

    async def file(self, actor: Actor, project: str, number: int, name: str) -> RawFile:
        ref = await self.projects.require(actor, project)
        run = await self._by_number(ref.id, number)
        found = await self._file(run, name)
        await self._record_pull(actor, run)
        self.activity.record(actor, ref.id, "pull_run", "runs", f"#{number} · {name}")
        await self.session.commit()
        return RawFile(self.ctx.blobs.path(ref.workspace_id, found.sha256), name, found.content_type)

    async def count(self, project_id: UUID) -> int:
        return await self.session.scalar(select(func.count(Run.id)).where(Run.project_id == project_id)) or 0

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

    async def _record_pull(self, actor: Actor, run: Run) -> None:
        """A read by a machine other than the author marks the run pulled (the 'not pulled' filter)."""
        if actor.machine_id is None or actor.machine_id == run.machine_id:
            return
        # ON CONFLICT: two parallel reads by the same machine must not fail on the primary key.
        await self.session.execute(
            pg_insert(RunPull)
            .values(run_id=run.id, machine_id=actor.machine_id, pulled_at=self.ctx.clock.now())
            .on_conflict_do_nothing(index_elements=["run_id", "machine_id"])
        )
        await self.session.commit()

    async def _by_key(self, project_id: UUID, client_key: str) -> Run | None:
        return await self.session.scalar(select(Run).where(Run.project_id == project_id, Run.client_key == client_key))

    async def _by_number(self, project_id: UUID, number: int) -> Run:
        run = await self.session.scalar(select(Run).where(Run.project_id == project_id, Run.number == number))
        if run is None:
            raise NotFound(f"No run #{number}; list_runs shows the runs of this project.")
        return run

    async def _file(self, run: Run, name: str) -> RunFile:
        found = await self.session.scalar(select(RunFile).where(RunFile.run_id == run.id, RunFile.name == name))
        if found is None:
            names = (await self.session.scalars(select(RunFile.name).where(RunFile.run_id == run.id))).all()
            raise NotFound(f"Run #{run.number} has no file {name!r}; it has: {', '.join(names) or 'no files'}.")
        return found

    async def _out(self, run: Run, workspace_id: UUID) -> RunOut:
        files = (
            await self.session.scalars(select(RunFile).where(RunFile.run_id == run.id).order_by(RunFile.name))
        ).all()
        build = (await self.builds.versions_by_id({run.build_id})).get(run.build_id) if run.build_id else None
        pulled = await self._pulled_by(run.id, workspace_id)
        return RunOut(
            number=run.number,
            name=run.name,
            build=build.version if build else None,
            build_revision=build.revision_number if build else None,
            status=run.status,
            summary=run.summary,
            environment=run.environment,
            error_count=run.error_count,
            files=[
                RunFileOut(
                    name=f.name,
                    size=f.size,
                    sha256=f.sha256,
                    is_text=f.is_text,
                    line_count=f.line_count,
                    error_count=f.error_count,
                )
                for f in files
            ],
            pushed_by=run.actor_label,
            pulled_by=pulled,
            created_at=run.created_at,
        )

    async def _pulled_by(self, run_id: UUID, workspace_id: UUID) -> list[str]:
        machine_ids = (await self.session.scalars(select(RunPull.machine_id).where(RunPull.run_id == run_id))).all()
        if not machine_ids:
            return []
        machines = await self.projects.identity.machines_by_ids(workspace_id, list(machine_ids))
        return sorted(m.name for m in machines.values())
