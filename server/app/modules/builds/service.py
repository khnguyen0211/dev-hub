"""Build use cases: publish (streamed files, SHA-256, the project revision at publish time), list, pin, download."""

import mimetypes
import re
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.builds.models import Build, BuildFile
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
        raise InvalidInput(f"File name {name!r} must be a plain name without folders or special characters.")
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

    async def revision_of(self, project_id: UUID, version: str) -> int:
        build = await self._by_version(project_id, version)
        return build.revision_number or 0

    async def publish(
        self, actor: Actor, project: str, meta: BuildMeta, uploads: list[tuple[str, BinaryIO]]
    ) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PUBLISH_BUILD)
        if done := await self.session.scalar(
            select(Build).where(Build.project_id == ref.id, Build.client_key == meta.client_key)
        ):
            return await self._out(done)
        if not 1 <= len(uploads) <= MAX_FILES:
            raise InvalidInput(f"A build has 1 to {MAX_FILES} files.")
        names = [validate_file_name(n) for n, _ in uploads]
        if len(set(names)) != len(names):
            raise InvalidInput("Two build files have the same name.")
        same_version = await self.session.scalar(
            select(Build).where(Build.project_id == ref.id, Build.version == meta.version)
        )
        if same_version is not None and same_version.client_key == meta.client_key:
            return await self._out(same_version)  # a retry whose first attempt committed meanwhile
        if same_version is not None:
            await self.activity.record_refusal(
                actor, ref.id, "publish_build", "builds", f"refused: build {meta.version} exists already"
            )
            raise Conflict(f"Build {meta.version} exists already; builds are never replaced. Use a new version.")
        newest = await self.files.newest_revision(ref.id)
        if meta.revision is not None and meta.revision > newest:
            raise InvalidInput(f"Revision {meta.revision} does not exist; the newest is r{newest}.")
        # Blobs first (content-addressed; an orphan from a failed insert is harmless), then one insert block.
        files: list[BuildFile] = []
        total = 0
        for name, source in uploads:
            blob = await self.ctx.blobs.put(ref.workspace_id, source, self.ctx.settings.max_build_file_bytes)
            total += blob.size
            files.append(
                BuildFile(
                    name=name,
                    sha256=blob.sha256,
                    size=blob.size,
                    content_type=mimetypes.guess_type(name)[0] or "application/octet-stream",
                )
            )
        build = Build(
            project_id=ref.id,
            version=meta.version,
            git_commit=meta.git_commit,
            notes=meta.notes,
            revision_number=meta.revision if meta.revision is not None else newest,
            actor_label=actor.label,
            machine_id=actor.machine_id,
            client_key=meta.client_key,
        )
        self.session.add(build)
        try:
            await self.session.flush()
            for file in files:
                file.build_id = build.id
                self.session.add(file)
            self.activity.record(
                actor,
                ref.id,
                "publish_build",
                "builds",
                f"{meta.version} · r{build.revision_number} · {len(uploads)} file(s) · {total} bytes",
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            # The same client_key raced in from a retry: answer with the build the first call stored.
            if done := await self.session.scalar(
                select(Build).where(Build.project_id == ref.id, Build.client_key == meta.client_key)
            ):
                return await self._out(done)
            raise Conflict(f"Build {meta.version} was published at the same time by another call.") from exc
        return await self._out(build)

    async def list_rows(self, ref: ProjectRef, limit: int) -> list[BuildOut]:
        rows = (
            await self.session.scalars(
                select(Build).where(Build.project_id == ref.id).order_by(Build.created_at.desc()).limit(limit)
            )
        ).all()
        return [await self._out(b) for b in rows]

    async def get(self, actor: Actor, project: str, version: str) -> BuildOut:
        ref = await self.projects.require(actor, project)
        return await self._out(await self._by_version(ref.id, version))

    async def build_id(self, ref: ProjectRef, version: str) -> UUID:
        return (await self._by_version(ref.id, version)).id

    async def versions_by_id(self, ids: set[UUID]) -> dict[UUID, Build]:
        if not ids:
            return {}
        return {b.id: b for b in await self.session.scalars(select(Build).where(Build.id.in_(ids)))}

    async def file(self, actor: Actor, project: str, version: str, name: str) -> RawFile:
        ref = await self.projects.require(actor, project)
        build = await self._by_version(ref.id, version)
        found = await self.session.scalar(
            select(BuildFile).where(BuildFile.build_id == build.id, BuildFile.name == name)
        )
        if found is None:
            raise NotFound(f"Build {version} has no file {name}.")
        self.activity.record(actor, ref.id, "pull_build", "builds", f"{version} · {name}")
        await self.session.commit()
        return RawFile(self.ctx.blobs.path(ref.workspace_id, found.sha256), name, found.content_type)

    async def pin(self, actor: Actor, project: str, version: str, pinned: bool) -> BuildOut:
        ref = await self.projects.require(actor, project, Permission.PIN_BUILD)
        build = await self._by_version(ref.id, version)
        build.pinned = pinned
        self.activity.record(actor, ref.id, "pin_build", "builds", f"{version} {'pinned' if pinned else 'unpinned'}")
        await self.session.commit()
        return await self._out(build)

    async def _by_version(self, project_id: UUID, version: str) -> Build:
        build = await self.session.scalar(select(Build).where(Build.project_id == project_id, Build.version == version))
        if build is None:
            raise NotFound(f"No build {version!r}; list_builds shows the published versions.")
        return build

    async def _out(self, build: Build) -> BuildOut:
        files = (
            await self.session.scalars(select(BuildFile).where(BuildFile.build_id == build.id).order_by(BuildFile.name))
        ).all()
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
