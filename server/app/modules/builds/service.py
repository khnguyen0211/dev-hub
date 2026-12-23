"""Build use cases: publish (streamed files, SHA-256, the project revision at publish time), list, pin, download,
lines of a text file. The files' rules, intake and reading are the records module's (plan 005 D5.3)."""

from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.builds.models import Build, BuildFile
from app.modules.builds.repository import BuildsRepository, NewBuild, NewBuildFile
from app.modules.builds.schemas import BuildFileLinesOut, BuildFileOut, BuildMeta, BuildOut
from app.modules.files.service import FilesService
from app.modules.projects.domain import Permission
from app.modules.projects.schemas import ProjectRef
from app.modules.projects.service import ProjectsService
from app.modules.records.domain import build_policy, check_record_files, refusal
from app.modules.records.intake import RecordIntake
from app.modules.records.reading import RecordReader
from app.modules.records.repeating import digests_of
from app.modules.records.schemas import RecordFileRef
from app.shared.actor import Actor, require_web_session
from app.shared.content_kind import ContentKind
from app.shared.errors import Conflict, InvalidInput, NotFound
from app.shared.ports import RawFile
from app.shared.repeated_key import check_repeat

if TYPE_CHECKING:
    from app.services import AppContext


class BuildsService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        files: FilesService,
        activity: ActivityService,
        intake: RecordIntake,
        reader: RecordReader,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.files = files
        self.activity = activity
        self.intake = intake
        self.reader = reader
        self.repo = BuildsRepository(session)
        self.policy = build_policy(ctx.settings)

    async def revision_of(self, project_id: UUID, version: str) -> int:
        build = await self._by_version(project_id, version)
        return build.revision_number or 0

    async def publish(
        self, actor: Actor, project: str, meta: BuildMeta, uploads: list[tuple[str, BinaryIO]]
    ) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PUBLISH_BUILD)
        if done := await self.repo.by_key(ref.id, meta.client_key):
            return await self._repeated(actor, done, meta, uploads)
        if problems := check_record_files([n for n, _ in uploads], self.policy):
            raise refusal(problems, len(uploads), self.policy)
        same_version = await self.repo.by_version(ref.id, meta.version)
        if same_version is not None and same_version.client_key == meta.client_key:
            # A retry whose first attempt committed meanwhile.
            return await self._repeated(actor, same_version, meta, uploads)
        if same_version is not None:
            await self.activity.record_refusal(
                actor, ref.id, "publish_build", "builds", f"refused: build {meta.version} exists already"
            )
            raise Conflict(
                f"Build {meta.version} exists already; builds are never replaced.",
                fix=f"Publish with a new version, such as {meta.version}-2.",
            )
        newest = await self.files.newest_revision(ref.id)
        if meta.revision is not None and meta.revision > newest:
            raise InvalidInput(
                f"Revision {meta.revision} does not exist; the newest is r{newest}.",
                fix=f"Give a revision from 1 to {newest}, or leave it out to use r{newest}.",
            )
        # Blobs first (content-addressed; an orphan from a failed insert is harmless), then one insert block.
        # No transaction stays open while files go to the remote store (plan 002): it can take minutes.
        await self.session.rollback()
        staged = await self.intake.stage(ref.workspace_id, uploads, self.policy)
        files = [
            NewBuildFile(s.name, s.sha256, s.size, s.content_type, kind=s.kind.value, line_count=s.line_count)
            for s in staged
        ]
        total = sum(s.size for s in staged)
        revision = meta.revision if meta.revision is not None else newest
        new = NewBuild(
            project_id=ref.id,
            version=meta.version,
            git_commit=meta.git_commit,
            notes=meta.notes,
            revision_number=revision,
            actor_label=actor.label,
            user_id=actor.user_id,
            device_id=actor.device_id,
            client_key=meta.client_key,
        )
        count = len(uploads)

        async def write() -> Build:
            row = await self.repo.add(new, files)
            summary = f"{meta.version} · r{revision} · {count} file{'s' if count != 1 else ''} · {total} bytes"
            self.activity.record(actor, ref.id, "publish_build", "builds", summary)
            return row

        build = await write_or_conflict(self.session, write)
        if build is None:
            # The same client_key raced in from a retry: answer with the build the first call stored.
            if done := await self.repo.by_key(ref.id, meta.client_key):
                return await self._repeated(actor, done, meta, uploads)
            raise Conflict(
                f"Build {meta.version} was published at the same time by another call.",
                fix="List the builds: if it is yours, it is there; otherwise publish with a new version.",
            )
        return await self._out(build)

    async def list_rows(self, ref: ProjectRef, limit: int, before: str | None = None) -> list[tuple[UUID, BuildOut]]:
        """The newest builds (published before the version `before`) with their ids, newest first; the files of all of
        them are one statement."""
        rows = await self.repo.newest(
            ref.id, limit, await self._by_version(ref.id, before) if before is not None else None
        )
        files = await self.repo.files_by_build([b.id for b in rows])
        return [(b.id, _build_out(b, files[b.id])) for b in rows]

    async def count(self, project_id: UUID) -> int:
        return await self.repo.count(project_id)

    async def get(self, actor: Actor, project: str, version: str) -> BuildOut:
        ref = await self.projects.require(actor, project)
        return await self._out(await self._by_version(ref.id, version))

    async def build_id(self, ref: ProjectRef, version: str) -> UUID:
        return (await self._by_version(ref.id, version)).id

    async def versions_by_id(self, ids: set[UUID]) -> dict[UUID, Build]:
        return await self.repo.by_ids(ids)

    async def file(self, actor: Actor, project: str, version: str, name: str) -> RawFile:
        ref = await self.projects.require(actor, project)
        build = await self._by_version(ref.id, version)
        found = await self._file(build, name)
        self.activity.record(actor, ref.id, "pull_build", "builds", f"{version} · {name}")
        await self.session.commit()
        return RawFile(await self.ctx.storage.local_path(ref.workspace_id, found.sha256), name, found.content_type)

    async def file_lines(
        self, actor: Actor, project: str, version: str, name: str, from_line: int, limit: int, grep: str | None
    ) -> BuildFileLinesOut:
        """Lines of a build's text file (release notes, a manifest); archives and binaries are refused."""
        ref = await self.projects.require(actor, project)
        build = await self._by_version(ref.id, version)
        found = await self._file(build, name)
        file = RecordFileRef(found.name, found.sha256, found.kind, found.line_count)

        async def remember(kind: str, line_count: int | None) -> None:
            self.repo.set_measure(found, kind, line_count)
            await self.session.commit()

        got = await self.reader.lines(ref.workspace_id, file, self.policy, version, from_line, limit, grep, remember)
        return BuildFileLinesOut(
            version=version,
            file=name,
            total_lines=got.total_lines,
            from_line=got.from_line,
            grep=grep or None,
            lines=got.lines,
            next_from_line=got.next_from_line,
            published_by=build.actor_label,
            published_at=build.created_at,
        )

    async def pin(self, actor: Actor, project: str, version: str, pinned: bool) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PIN_BUILD)
        build = await self._by_version(ref.id, version)
        self.repo.set_pinned(build, pinned)
        self.activity.record(actor, ref.id, "pin_build", "builds", f"{version} {'pinned' if pinned else 'unpinned'}")
        await self.session.commit()
        return await self._out(build)

    async def delete(self, actor: Actor, project: str, version: str) -> None:
        """Removes a build (owner, on the web: ADR 0032); its runs stay, without a build. A pinned one is kept."""
        ref = await self.projects.require(actor, project, Permission.DELETE_RECORDS)
        require_web_session(actor, "Deleting a build")
        build = await self._by_version(ref.id, version)
        if build.pinned:
            raise Conflict(
                f"Build {version} is pinned, so it is kept.",
                fix="Unpin it first (pin_build with pinned=false), then delete it.",
            )
        count = len(await self.repo.files_of(build.id))
        await self.repo.delete(build)
        self.activity.record(
            actor, ref.id, "delete_build", "builds", f"{version} · {count} file{'s' if count != 1 else ''}"
        )
        await self.session.commit()

    async def _by_version(self, project_id: UUID, version: str) -> Build:
        build = await self.repo.by_version(project_id, version)
        if build is None:
            raise NotFound(
                f"There is no build {version!r} in this project.",
                fix="Use a version that list_builds shows.",
            )
        return build

    async def _file(self, build: Build, name: str) -> BuildFile:
        found = await self.repo.file(build.id, name)
        if found is None:
            names = [f.name for f in await self.repo.files_of(build.id)]
            raise NotFound(
                f"Build {build.version} has no file {name!r}.",
                fix=f"Use one of its files: {', '.join(names) or 'it has none'}.",
            )
        return found

    async def _repeated(
        self, actor: Actor, done: Build, meta: BuildMeta, uploads: list[tuple[str, BinaryIO]]
    ) -> BuildOut:
        """The stored build as the answer to a repeated call; a refusal when the key was used for another (ADR 0030)."""
        stored, stored_by = await self._out(done), done.user_id
        await self.session.rollback()  # no transaction open while a large upload is read again
        equal = {
            "version": stored.version == meta.version,
            "git_commit": stored.git_commit == meta.git_commit,
            "notes": stored.notes == meta.notes,
            "revision": meta.revision in (None, stored.revision),
            "files": sorted((f.name, f.sha256) for f in stored.files) == await digests_of(uploads),
        }
        check_repeat(actor, stored_by, f"build {stored.version}", stored.published_by, equal)
        return stored

    async def _out(self, build: Build) -> BuildOut:
        return _build_out(build, await self.repo.files_of(build.id))


def _build_out(build: Build, files: list[BuildFile]) -> BuildOut:
    return BuildOut(
        version=build.version,
        revision=build.revision_number,
        git_commit=build.git_commit,
        notes=build.notes,
        pinned=build.pinned,
        published_by=build.actor_label,
        created_at=build.created_at,
        files=[BuildFileOut(name=f.name, size=f.size, sha256=f.sha256, kind=ContentKind(f.kind)) for f in files],
    )
