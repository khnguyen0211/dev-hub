"""Run use cases: push (linked to a build, error lines counted), list with filters, log slices, download."""

import io
import mimetypes
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.infra.text_files import read_line_slice, scan_text_file
from app.modules.activity.service import ActivityService
from app.modules.builds.service import MAX_FILES, BuildsService, validate_file_name
from app.modules.devices.service import DevicesService
from app.modules.projects.domain import Permission
from app.modules.projects.service import ProjectsService
from app.modules.runs.models import Run, RunFile
from app.modules.runs.repository import NewRun, NewRunFile, RunFilter, RunsRepository
from app.modules.runs.schemas import LogLine, LogSliceOut, RunFileOut, RunMeta, RunOut, RunPage
from app.modules.users.service import UsersService
from app.shared.actor import Actor, who_label
from app.shared.errors import Conflict, InvalidInput, NotFound, TooLarge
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
        devices: DevicesService,
        users: UsersService,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.builds = builds
        self.activity = activity
        self.devices = devices
        self.users = users
        self.repo = RunsRepository(session)

    async def push(self, actor: Actor, project: str, meta: RunMeta, uploads: list[tuple[str, BinaryIO]]) -> RunOut:
        ref = await self.projects.require(actor, project, Permission.PUSH_RUN)
        if done := await self._by_key(ref.id, meta.client_key):
            return await self._out(done)
        if len(uploads) > MAX_FILES:
            raise InvalidInput(
                f"A run has at most {MAX_FILES} files; {len(uploads)} were given.",
                fix=f"Pass at most {MAX_FILES} files; zip the rest.",
            )
        names = [validate_file_name(n) for n, _ in uploads]
        if len(set(names)) != len(names):
            raise InvalidInput("Two run files have the same name.", fix="Rename one of them, or pass only one.")
        build_id = await self.builds.build_id(ref, meta.build) if meta.build else None
        # Store and scan the files before taking the project lock, so a 500 MB log does not block other writes
        # (tech design D5.3); an orphan blob from a failed insert is harmless (content-addressed).
        await self.session.rollback()  # no transaction open while files go to the remote store (plan 002)
        files: list[NewRunFile] = []
        for name, source in uploads:
            blob = await self.ctx.storage.store(ref.workspace_id, source, self.ctx.settings.max_run_file_bytes)
            scan = await scan_text_file(await self.ctx.storage.local_path(ref.workspace_id, blob.sha256))
            files.append(
                NewRunFile(
                    name=name,
                    sha256=blob.sha256,
                    size=blob.size,
                    content_type=mimetypes.guess_type(name)[0]
                    or ("text/plain" if scan.is_text else "application/octet-stream"),
                    is_text=scan.is_text,
                    line_count=scan.line_count,
                    error_count=scan.error_count,
                    kind=scan.kind,
                )
            )
        await self.projects.lock(ref.id)  # gap-free run numbers
        if done := await self._by_key(ref.id, meta.client_key):  # a retry that waited on the lock
            return await self._out(done)
        number = await self.repo.newest_number(ref.id) + 1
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
            if done := await self._by_key(ref.id, meta.client_key):
                return await self._out(done)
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
        runs = [await self._out(r) for r in rows[:size]]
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
        if not found.is_text:
            raise InvalidInput(
                f"{file} is not a text file; dev-hub reads text files only.",
                fix=f"Download it with `devhub pull-run {number}` and open it on your computer.",
            )
        picked = await read_line_slice(
            await self.ctx.storage.local_path(ref.workspace_id, found.sha256),
            from_line,
            max(1, min(limit, MAX_SLICE)),
            grep or None,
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
        return RawFile(await self.ctx.storage.local_path(ref.workspace_id, found.sha256), name, found.content_type)

    async def count(self, project_id: UUID) -> int:
        return await self.repo.count(project_id)

    async def stats_by_build(self, project_id: UUID) -> dict[UUID, tuple[int, int, int]]:
        """Per build id: (runs, error lines, failed runs)."""
        return await self.repo.stats_by_build(project_id)

    async def _record_pull(self, actor: Actor, run: Run) -> None:
        """A read from a device of a user other than the author marks the run pulled (D5.8, the 'not pulled' filter)."""
        if actor.device_id is None or actor.user_id == run.user_id:
            return
        await self.repo.mark_pulled(run.id, actor.device_id, self.ctx.clock.now())
        await self.session.commit()

    async def _by_key(self, project_id: UUID, client_key: str) -> Run | None:
        return await self.repo.by_key(project_id, client_key)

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
        files = await self.repo.files_of(run.id)
        build = (await self.builds.versions_by_id({run.build_id})).get(run.build_id) if run.build_id else None
        pulled = await self._pulled_by(run.id)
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

    async def _pulled_by(self, run_id: UUID) -> list[str]:
        device_ids = await self.repo.pulled_by(run_id)
        if not device_ids:
            return []
        devices = await self.devices.devices_by_ids(device_ids)
        users = await self.users.users_by_ids([d.user_id for d in devices.values()])
        return sorted(who_label(users[d.user_id].name, d.name) for d in devices.values())
