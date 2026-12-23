"""Run use cases: push (linked to a build, error lines counted), list with filters, log slices, download. The files'
rules, intake and reading are the records module's (plan 005 D5.3)."""

import io
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.builds.service import BuildsService
from app.modules.devices.service import DevicesService
from app.modules.projects.domain import Permission
from app.modules.projects.service import ProjectsService
from app.modules.records.domain import check_record_files, refusal, run_policy
from app.modules.records.intake import RecordIntake
from app.modules.records.reading import RecordReader
from app.modules.records.repeating import Digests, digests_of
from app.modules.records.schemas import RecordFileRef
from app.modules.runs.models import Run, RunFile
from app.modules.runs.presenting import RunPresenter
from app.modules.runs.repository import NewRun, NewRunFile, RunFilter, RunsRepository
from app.modules.runs.schemas import LogSliceOut, RunMeta, RunOut, RunPage
from app.modules.users.service import UsersService
from app.shared.actor import Actor, require_web_session
from app.shared.errors import Conflict, NotFound, TooLarge
from app.shared.paging import clamp_limit, decode_cursor, encode_cursor
from app.shared.ports import RawFile
from app.shared.repeated_key import check_repeat

if TYPE_CHECKING:
    from app.services import AppContext


class RunsService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        builds: BuildsService,
        activity: ActivityService,
        devices: DevicesService,
        users: UsersService,
        intake: RecordIntake,
        reader: RecordReader,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.builds = builds
        self.activity = activity
        self.intake = intake
        self.reader = reader
        self.repo = RunsRepository(session)
        self.presenter = RunPresenter(self.repo, builds, devices, users)
        self.policy = run_policy(ctx.settings)

    async def push(self, actor: Actor, project: str, meta: RunMeta, uploads: list[tuple[str, BinaryIO]]) -> RunOut:
        ref = await self.projects.require(actor, project, Permission.PUSH_RUN)
        if done := await self.repo.by_key(ref.id, meta.client_key):
            out, stored_by = await self._out(done), done.user_id
            await self.session.rollback()  # no transaction open while a large upload is read again
            return _same_run(actor, out, stored_by, meta, await digests_of(uploads))
        if problems := check_record_files([n for n, _ in uploads], self.policy):
            raise refusal(problems, len(uploads), self.policy)
        build_id = await self.builds.build_id(ref, meta.build) if meta.build else None
        # Store and scan the files before taking the project lock, so a 500 MB log does not block other writes
        # (tech design D5.3); an orphan blob from a failed insert is harmless (content-addressed).
        await self.session.rollback()  # no transaction open while files go to the remote store (plan 002)
        staged = await self.intake.stage(ref.workspace_id, uploads, self.policy)
        files = [
            NewRunFile(
                name=s.name,
                sha256=s.sha256,
                size=s.size,
                content_type=s.content_type,
                is_text=s.is_text,
                line_count=s.line_count,
                error_count=s.error_count,
                kind=s.kind,
            )
            for s in staged
        ]
        sent = sorted((f.name, f.sha256) for f in files)
        await self.projects.lock(ref.id)  # one push at a time takes a number
        if done := await self.repo.by_key(ref.id, meta.client_key):  # a retry that waited on the lock
            return _same_run(actor, await self._out(done), done.user_id, meta, sent)
        number = await self.projects.take_run_number(ref.id, await self.repo.newest_number(ref.id))
        errors = sum(f.error_count for f in files)
        new = NewRun(
            project_id=ref.id,
            number=number,
            name=meta.name,
            build_id=build_id,
            status=meta.status,
            summary=meta.summary,
            environment=meta.environment,
            error_count=errors,
            actor_label=actor.label,
            user_id=actor.user_id,
            device_id=actor.device_id,
            client_key=meta.client_key,
        )

        async def write() -> Run:
            row = await self.repo.add(new, files)
            summary = f"#{number} {meta.name} · {meta.build or 'no build'} · {meta.status} · {errors} error lines"
            self.activity.record(actor, ref.id, "push_run", "runs", summary)
            return row

        run = await write_or_conflict(self.session, write)
        if run is None:  # the same client_key raced in from a retry
            if done := await self.repo.by_key(ref.id, meta.client_key):
                return _same_run(actor, await self._out(done), done.user_id, meta, sent)
            raise Conflict(
                f"Run {meta.name}: another push with the same client_key was stored meanwhile; nothing was taken.",
                fix="List the runs: the stored one is there; push again only with a new client_key.",
            )
        return await self._out(run)

    async def push_text(self, actor: Actor, project: str, meta: RunMeta, logs: list[tuple[str, str]]) -> RunOut:
        """Push a run with small inline text logs (MCP `push_run`)."""
        limit = self.ctx.settings.mcp_inline_max_bytes
        uploads: list[tuple[str, BinaryIO]] = []
        for name, content in logs:
            data = content.encode("utf-8")
            if len(data) > limit:
                raise TooLarge(
                    f"{name} is larger than the {limit} bytes an inline log may have.",
                    fix="Push it as a file with `devhub push-run`.",
                )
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
        before = decode_cursor(cursor)
        where = RunFilter(
            build_id=await self.builds.build_id(ref, build) if build else None,
            has_errors=has_errors,
            not_pulled=bool(not_pulled),
            before_number=int(before) if before is not None else None,
        )
        rows = await self.repo.page(ref.id, where, size + 1)
        runs = await self.presenter.out_many(rows[:size])
        return RunPage(runs=runs, next_cursor=encode_cursor(rows[size - 1].number) if len(rows) > size else None)

    async def get(self, actor: Actor, project: str, number: int) -> RunOut:
        ref = await self.projects.require(actor, project)
        return await self._out(await self._by_number(ref.id, number))

    async def log_slice(
        self, actor: Actor, project: str, number: int, file: str, from_line: int, limit: int, grep: str | None
    ) -> LogSliceOut:
        ref = await self.projects.require(actor, project)
        run = await self._by_number(ref.id, number)
        found = await self._file(run, file)
        ref_file = RecordFileRef(found.name, found.sha256, found.kind, found.line_count)
        got = await self.reader.lines(ref.workspace_id, ref_file, self.policy, str(number), from_line, limit, grep)
        await self._record_pull(actor, run)
        return LogSliceOut(
            run=number,
            file=file,
            total_lines=got.total_lines,
            from_line=got.from_line,
            grep=grep or None,
            lines=got.lines,
            next_from_line=got.next_from_line,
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
        return RawFile(await self.ctx.storage.local_path(ref.workspace_id, found.sha256), name, found.content_type)

    async def delete(self, actor: Actor, project: str, number: int) -> None:
        """Removes a run and its files (owner, on the web: ADR 0032). Its number is not given again (ADR 0025)."""
        ref = await self.projects.require(actor, project, Permission.DELETE_RECORDS)
        require_web_session(actor, "Deleting a run")
        run = await self._by_number(ref.id, number)
        await self.repo.delete(run)
        self.activity.record(actor, ref.id, "delete_run", "runs", f"#{number} {run.name}")
        await self.session.commit()

    async def count(self, project_id: UUID) -> int:
        return await self.repo.count(project_id)

    async def stats_by_build(self, project_id: UUID) -> dict[UUID, tuple[int, int, int]]:
        """Per build id: (runs, error lines, failed runs)."""
        return await self.repo.stats_by_build(project_id)

    async def _record_pull(self, actor: Actor, run: Run) -> None:
        """A read from a device other than the one that pushed the run marks it pulled (the 'not pulled' filter)."""
        if actor.device_id is None or actor.device_id == run.device_id:
            return
        await self.repo.mark_pulled(run.id, actor.device_id, self.ctx.clock.now())
        await self.session.commit()

    async def _by_number(self, project_id: UUID, number: int) -> Run:
        run = await self.repo.by_number(project_id, number)
        if run is None:
            raise NotFound(f"There is no run #{number} in this project.", fix="Use a run number that list_runs shows.")
        return run

    async def _file(self, run: Run, name: str) -> RunFile:
        found = await self.repo.file(run.id, name)
        if found is None:
            names = [f.name for f in await self.repo.files_of(run.id)]
            raise NotFound(
                f"Run #{run.number} has no file {name!r}.",
                fix=f"Use one of its files: {', '.join(names) or 'it has none'}.",
            )
        return found

    async def _out(self, run: Run) -> RunOut:
        return await self.presenter.out(run)


def _same_run(actor: Actor, stored: RunOut, stored_by: UUID | None, meta: RunMeta, sent: Digests) -> RunOut:
    """The stored run as the answer to a repeated push; a refusal when the key was used for another run (ADR 0030)."""
    equal = {
        "name": stored.name == meta.name,
        "build": stored.build == meta.build,
        "status": stored.status == meta.status,
        "summary": stored.summary == meta.summary,
        "environment": stored.environment == meta.environment,
        "files": sorted((f.name, f.sha256) for f in stored.files) == sent,
    }
    check_repeat(actor, stored_by, f"run #{stored.number}", stored.pushed_by, equal)
    return stored
