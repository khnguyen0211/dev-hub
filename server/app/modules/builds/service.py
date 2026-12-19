"""Build use cases: publish (streamed files, SHA-256, the project revision at publish time), list, pin, download."""

import mimetypes
import re
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.builds.models import Build
from app.modules.builds.repository import BuildsRepository, NewBuild, NewBuildFile
from app.modules.builds.schemas import BuildFileOut, BuildMeta, BuildOut
from app.modules.files.service import FilesService
from app.modules.projects.domain import Permission
from app.modules.projects.schemas import ProjectRef
from app.modules.projects.service import ProjectsService
from app.shared.actor import Actor
from app.shared.errors import Conflict, InvalidInput, NotFound
from app.shared.ports import RawFile

if TYPE_CHECKING:
    from app.services import AppContext

FILE_NAME = re.compile(r"^[^\x00-\x1f/\\:*?\"<>|]{1,200}$")
MAX_FILES = 20


def validate_file_name(name: str) -> str:
    if not FILE_NAME.match(name) or name in (".", "..") or name != name.strip():
        raise InvalidInput(
            f"File name {name!r} is not a plain name: it has a folder separator or a special character.",
            fix="Pass files by plain names; zip a folder and pass the .zip.",
        )
    return name


class BuildsService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        files: FilesService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.files = files
        self.activity = activity
        self.repo = BuildsRepository(session)

    async def revision_of(self, project_id: UUID, version: str) -> int:
        build = await self._by_version(project_id, version)
        return build.revision_number or 0

    async def publish(
        self, actor: Actor, project: str, meta: BuildMeta, uploads: list[tuple[str, BinaryIO]]
    ) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PUBLISH_BUILD)
        if done := await self.repo.by_key(ref.id, meta.client_key):
            return await self._out(done)
        if not 1 <= len(uploads) <= MAX_FILES:
            raise InvalidInput(
                f"A build has 1 to {MAX_FILES} files; {len(uploads)} were given.",
                fix=f"Pass 1 to {MAX_FILES} files; zip some of them if there are more.",
            )
        names = [validate_file_name(n) for n, _ in uploads]
        if len(set(names)) != len(names):
            raise InvalidInput("Two build files have the same name.", fix="Rename one of them, or pass only one.")
        same_version = await self.repo.by_version(ref.id, meta.version)
        if same_version is not None and same_version.client_key == meta.client_key:
            return await self._out(same_version)  # a retry whose first attempt committed meanwhile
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
        files: list[NewBuildFile] = []
        total = 0
        for name, source in uploads:
            blob = await self.ctx.storage.store(ref.workspace_id, source, self.ctx.settings.max_build_file_bytes)
            total += blob.size
            content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
            files.append(NewBuildFile(name=name, sha256=blob.sha256, size=blob.size, content_type=content_type))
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
                return await self._out(done)
            raise Conflict(
                f"Build {meta.version} was published at the same time by another call.",
                fix="List the builds: if it is yours, it is there; otherwise publish with a new version.",
            )
        return await self._out(build)

    async def list_rows(self, ref: ProjectRef, limit: int) -> list[BuildOut]:
        return [await self._out(b) for b in await self.repo.newest(ref.id, limit)]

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
        found = await self.repo.file(build.id, name)
        if found is None:
            raise NotFound(
                f"Build {version} has no file {name}.", fix="List the build's files (list_builds) and use one."
            )
        self.activity.record(actor, ref.id, "pull_build", "builds", f"{version} · {name}")
        await self.session.commit()
        return RawFile(await self.ctx.storage.local_path(ref.workspace_id, found.sha256), name, found.content_type)

    async def pin(self, actor: Actor, project: str, version: str, pinned: bool) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PIN_BUILD)
        build = await self._by_version(ref.id, version)
        self.repo.set_pinned(build, pinned)
        self.activity.record(actor, ref.id, "pin_build", "builds", f"{version} {'pinned' if pinned else 'unpinned'}")
        await self.session.commit()
        return await self._out(build)

    async def _by_version(self, project_id: UUID, version: str) -> Build:
        build = await self.repo.by_version(project_id, version)
        if build is None:
            raise NotFound(
                f"There is no build {version!r} in this project.",
                fix="Use a version that list_builds shows.",
            )
        return build

    async def _out(self, build: Build) -> BuildOut:
        files = await self.repo.files_of(build.id)
        return BuildOut(
            version=build.version,
            revision=build.revision_number,
            git_commit=build.git_commit,
            notes=build.notes,
            pinned=build.pinned,
            published_by=build.actor_label,
            created_at=build.created_at,
            files=[BuildFileOut(name=f.name, size=f.size, sha256=f.sha256) for f in files],
        )
