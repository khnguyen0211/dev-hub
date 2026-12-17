"""File write use cases: push (whole or nothing, one revision), delete (tombstones), revision resolution."""

import hashlib
import io
import mimetypes
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.files.domain import CurrentFile, FolderRule, PushItem, PushPlan, plan_push
from app.modules.files.models import FileVersion, Revision
from app.modules.files.repository import FilesRepository
from app.modules.files.schemas import DeleteIn, PushFileIn, PushFileResult, PushManifest, PushResult
from app.modules.projects.domain import Permission
from app.modules.projects.schemas import ProjectRef
from app.modules.projects.service import ProjectsService
from app.shared.actor import Actor
from app.shared.errors import Conflict, InvalidInput, NotFound, PushRefused, TooLarge
from app.shared.text import count_lines, decode_text

if TYPE_CHECKING:
    from app.services import AppContext

BuildRevisionLookup = Callable[[UUID, str], Awaitable[int]]


class FilesService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        activity: ActivityService,
        build_revision: BuildRevisionLookup,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.activity = activity
        self.repo = FilesRepository(session)
        self.build_revision = build_revision

    async def newest_revision(self, project_id: UUID) -> int:
        return await self.repo.newest_revision(project_id)

    async def count_at(self, project_id: UUID, revision: int) -> int:
        return await self.repo.count_at(project_id, revision)

    async def recent_revisions(self, project_id: UUID, limit: int) -> list[tuple[Revision, int]]:
        return await self.repo.revisions(project_id, None, limit)

    async def resolve_revision(self, ref: ProjectRef, revision: int | None, build: str | None) -> int:
        """The revision to read: a build's revision, an explicit one, or the newest."""
        if revision is not None and build is not None:
            raise InvalidInput("Give either revision or build, not both.")
        newest = await self.repo.newest_revision(ref.id)
        if build is not None:
            return await self.build_revision(ref.id, build)
        if revision is not None:
            if revision < 1 or revision > newest:
                raise NotFound(f"Revision {revision} does not exist; the newest is r{newest}.")
            return revision
        return newest

    # ---- push -----------------------------------------------------------------------------------
    async def push(self, actor: Actor, project: str, manifest: PushManifest, parts: dict[int, BinaryIO]) -> PushResult:
        ref = await self.projects.require(actor, project, Permission.WRITE_FILES)
        if not manifest.dry_run and (done := await self.repo.revision_by_key(ref.id, manifest.client_key)):
            return await self._stored_result(done)
        await self.projects.lock(ref.id)  # gap-free revision numbers under concurrent pushes
        # A retry that waited on the lock behind its own first attempt must get that result, not a stale refusal.
        if not manifest.dry_run and (done := await self.repo.revision_by_key(ref.id, manifest.client_key)):
            return await self._stored_result(done)
        plan = await self._plan(ref, manifest)
        if plan.problems:
            await self._refuse(actor, ref, plan)
        if manifest.dry_run:
            return PushResult(revision=None, dry_run=True, files=_results(plan))
        if not plan.changed:
            return PushResult(revision=await self.repo.newest_revision(ref.id), dry_run=False, files=_results(plan))
        stored = await self._store_parts(actor, ref, manifest, plan, parts)
        number = await self.repo.newest_revision(ref.id) + 1
        revision = Revision(
            project_id=ref.id,
            number=number,
            message=manifest.message,
            actor_label=actor.label,
            machine_id=actor.machine_id,
            client_key=manifest.client_key,
        )
        self.session.add(revision)
        await self.session.flush()
        folders = {f.path: f.id for f in await self.projects.folder_rows(ref.id)}
        for planned in plan.changed:
            self.session.add(
                FileVersion(
                    project_id=ref.id,
                    path=planned.path,
                    folder_id=folders[planned.folder_path],
                    version=planned.version,
                    revision_id=revision.id,
                    revision_number=number,
                    **stored[planned.path],
                )
            )
        changed = len(plan.changed)
        self.activity.record(
            actor,
            ref.id,
            "push_files",
            "files",
            f"r{number} · {changed} file{'s' if changed != 1 else ''} · {_folders_label(plan)}",
        )
        try:
            await self.session.commit()
        except IntegrityError:  # the same client_key raced in from a retry
            await self.session.rollback()
            if done := await self.repo.revision_by_key(ref.id, manifest.client_key):
                return await self._stored_result(done)
            raise
        return PushResult(revision=number, dry_run=False, files=_results(plan))

    async def push_text(
        self,
        actor: Actor,
        project: str,
        files: list[tuple[str, str, int | None]],
        message: str,
        client_key: str,
        dry_run: bool,
    ) -> PushResult:
        """Push small UTF-8 texts given inline (MCP `push_files`)."""
        limit, total = self.ctx.settings.mcp_inline_max_bytes, 0
        items: list[PushFileIn] = []
        parts: dict[int, BinaryIO] = {}
        for index, (path, content, base) in enumerate(files):
            data = content.encode("utf-8")
            total += len(data)
            if len(data) > limit or total > self.ctx.settings.mcp_call_max_bytes:
                raise TooLarge(
                    f"{path}: inline content is limited to {limit} bytes per file and "
                    f"{self.ctx.settings.mcp_call_max_bytes} per call; use `devhub push` for larger files."
                )
            items.append(
                PushFileIn(path=path, sha256=hashlib.sha256(data).hexdigest(), size=len(data), base_version=base)
            )
            parts[index] = io.BytesIO(data)
        manifest = PushManifest(client_key=client_key, message=message, dry_run=dry_run, files=items)
        return await self.push(actor, project, manifest, parts)

    async def delete(self, actor: Actor, project: str, data: DeleteIn) -> PushResult:
        ref = await self.projects.require(actor, project, Permission.DELETE_FILES)
        if done := await self.repo.revision_by_key(ref.id, data.client_key):
            return await self._stored_result(done)
        await self.projects.lock(ref.id)
        if done := await self.repo.revision_by_key(ref.id, data.client_key):  # retry that waited on the lock
            return await self._stored_result(done)
        current = await self.repo.newest_versions(ref.id, data.paths)
        missing = [p for p in data.paths if p not in current or current[p].sha256 is None]
        if missing:
            raise NotFound(f"Not in the newest revision: {', '.join(missing[:10])}.")
        number = await self.repo.newest_revision(ref.id) + 1
        revision = Revision(
            project_id=ref.id,
            number=number,
            message=data.message or "delete",
            actor_label=actor.label,
            machine_id=actor.machine_id,
            client_key=data.client_key,
        )
        self.session.add(revision)
        await self.session.flush()
        for path, old in current.items():
            self.session.add(
                FileVersion(
                    project_id=ref.id,
                    path=path,
                    folder_id=old.folder_id,
                    version=old.version + 1,
                    revision_id=revision.id,
                    revision_number=number,
                    sha256=None,
                    size=0,
                    content_type=old.content_type,
                )
            )
        self.activity.record(actor, ref.id, "delete_files", "files", f"r{number} · deleted {len(current)} file(s)")
        await self.session.commit()
        return PushResult(
            revision=number,
            dry_run=False,
            files=[PushFileResult(path=p, action="update", version=v.version + 1) for p, v in current.items()],
        )

    # ---- helpers --------------------------------------------------------------------------------
    async def _plan(self, ref: ProjectRef, manifest: PushManifest) -> PushPlan:
        folders = {
            f.path: FolderRule(f.path, list(f.allowed_extensions or []))
            for f in await self.projects.folder_rows(ref.id)
        }
        newest = await self.repo.newest_versions(ref.id, [f.path for f in manifest.files])
        current = {p: CurrentFile(v.version, v.sha256) for p, v in newest.items()}
        items = [PushItem(f.path, f.sha256.lower(), f.size, f.base_version) for f in manifest.files]
        return plan_push(items, folders, current, self.ctx.settings.max_file_bytes)

    async def _refuse(self, actor: Actor, ref: ProjectRef, plan: PushPlan) -> None:
        problems = [{"path": p.path, "code": p.code, "message": p.message} for p in plan.problems]
        summary = "refused: " + "; ".join(f"{p.path} ({p.code})" for p in plan.problems[:5])
        await self.activity.record_refusal(actor, ref.id, "push_files", "files", summary)
        count = len(problems)
        if plan.only_stale:
            raise Conflict(
                f"{count} file(s) changed on the server since you read them; nothing was taken. "
                "Pull, merge, and push again.",
                {"problems": problems},
            )
        raise PushRefused(
            f"The push was refused as a whole; nothing was taken. {count} problem(s): see details. "
            "get_project shows the folders and the file types each takes.",
            {"problems": problems},
        )

    async def _store_parts(
        self, actor: Actor, ref: ProjectRef, manifest: PushManifest, plan: PushPlan, parts: dict[int, BinaryIO]
    ) -> dict[str, dict[str, object]]:
        index_of = {f.path: i for i, f in enumerate(manifest.files)}
        wanted = {f.path: f for f in manifest.files}
        stored: dict[str, dict[str, object]] = {}
        for planned in plan.changed:
            source = parts.get(index_of[planned.path])
            if source is None:
                raise PushRefused(
                    f"No content was sent for {planned.path} (part file{index_of[planned.path]}).",
                    {"problems": [{"path": planned.path, "code": "missing_part", "message": "content part missing"}]},
                )
            blob = await self.ctx.blobs.put(ref.workspace_id, source, self.ctx.settings.max_file_bytes)
            if blob.sha256 != wanted[planned.path].sha256.lower():
                raise PushRefused(
                    f"The content of {planned.path} does not match its sha256; nothing was taken.",
                    {
                        "problems": [
                            {
                                "path": planned.path,
                                "code": "sha_mismatch",
                                "message": "content differs from the manifest",
                            }
                        ]
                    },
                )
            text = None
            if blob.size <= self.ctx.settings.text_max_bytes:
                text = decode_text(await self.ctx.blobs.read_head(ref.workspace_id, blob.sha256, blob.size))
            stored[planned.path] = {
                "sha256": blob.sha256,
                "size": blob.size,
                "content_type": mimetypes.guess_type(planned.path)[0]
                or ("text/plain" if text is not None else "application/octet-stream"),
                "text_content": text.replace("\x00", "") if text is not None else None,
                "line_count": count_lines(text) if text is not None else None,
            }
        return stored

    async def _stored_result(self, revision: Revision) -> PushResult:
        versions = await self.repo.versions_of_revision(revision.id)
        return PushResult(
            revision=revision.number,
            dry_run=False,
            files=[
                PushFileResult(path=v.path, action="add" if v.version == 1 else "update", version=v.version)
                for v in versions
            ],
        )


def _results(plan: PushPlan) -> list[PushFileResult]:
    return [PushFileResult(path=f.path, action=f.action, version=f.version) for f in plan.files]


def _folders_label(plan: PushPlan) -> str:
    folders = sorted({(f.folder_path or "(root)") + "/" for f in plan.changed})
    return ", ".join(folders[:3]) + (" …" if len(folders) > 3 else "")
