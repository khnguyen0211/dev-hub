"""File write use cases: push (whole or nothing, one revision), delete (tombstones), revision resolution."""

import hashlib
import io
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import write_or_conflict
from app.modules.activity.service import ActivityService
from app.modules.files.domain import CurrentFile, PushContext, PushItem, PushPlan, plan_push
from app.modules.files.models import Revision
from app.modules.files.moving import move_files
from app.modules.files.problems import FILES
from app.modules.files.push_content import stored_contents
from app.modules.files.repository import FilesRepository, NewRevision, NewVersion, StoredContent
from app.modules.files.schemas import DeleteIn, MoveIn, PushFileIn, PushFileResult, PushManifest, PushResult
from app.modules.projects.domain import Permission, ancestors
from app.modules.projects.folders_service import FoldersService
from app.modules.projects.schemas import ProjectRef
from app.modules.projects.service import ProjectsService
from app.shared.actor import Actor
from app.shared.errors import Conflict, InvalidInput, NotFound, PushRefused, TooLarge
from app.shared.names import name_key

if TYPE_CHECKING:
    from app.services import AppContext

BuildRevisionLookup = Callable[[UUID, str], Awaitable[int]]


class FilesService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        projects: ProjectsService,
        folders: FoldersService,
        activity: ActivityService,
        build_revision: BuildRevisionLookup,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.projects = projects
        self.folders = folders
        self.activity = activity
        self.repo = FilesRepository(session)
        self.build_revision = build_revision

    async def live_paths_by_key(self, project_id: UUID, keys: list[str]) -> dict[str, str]:
        """For the folders (injected by services.py): key → path of each live file whose name key is in `keys`."""
        return await self.repo.live_paths_by_key(project_id, keys) if keys else {}

    async def newest_revision(self, project_id: UUID) -> int:
        return await self.repo.newest_revision(project_id)

    async def count_at(self, project_id: UUID, revision: int) -> int:
        return await self.repo.count_at(project_id, revision)

    async def recent_revisions(self, project_id: UUID, limit: int) -> list[tuple[Revision, int]]:
        return await self.repo.revisions(project_id, None, limit)

    async def resolve_revision(self, ref: ProjectRef, revision: int | None, build: str | None) -> int:
        """The revision to read: a build's revision, an explicit one, or the newest."""
        if revision is not None and build is not None:
            raise InvalidInput(
                "Both revision and build were given; they name a point in two ways.",
                fix="Give either revision or build, not both.",
            )
        newest = await self.repo.newest_revision(ref.id)
        if build is not None:
            return await self.build_revision(ref.id, build)
        if revision is not None:
            if revision < 1 or revision > newest:
                raise NotFound(
                    f"Revision {revision} does not exist; the newest is r{newest}.",
                    fix=f"Give a revision from 1 to {newest}, or leave it out to read the newest.",
                )
            return revision
        return newest

    # ---- push -----------------------------------------------------------------------------------
    async def push(self, actor: Actor, project: str, manifest: PushManifest, parts: dict[int, BinaryIO]) -> PushResult:
        ref = await self.projects.require(actor, project, Permission.WRITE_FILES)
        if not manifest.dry_run and (done := await self.repo.revision_by_key(ref.id, manifest.client_key)):
            return await self.stored_result(done)
        # Store the sent parts before taking the project lock and without an open transaction: with a remote
        # store this is the slow step (plan 002), and it must not block other pushes or hold a connection.
        # A part the plan then refuses stays as an unreferenced blob (content-addressed, harmless).
        await self.session.rollback()
        staged = {
            i: await self.ctx.storage.store(ref.workspace_id, source, self.ctx.settings.max_file_bytes)
            for i, source in parts.items()
        }
        # Gap-free revision numbers under concurrent pushes; the setting is read again under the lock.
        ref = await self.projects.lock_current(ref)
        # A retry that waited on the lock behind its own first attempt must get that result, not a stale refusal.
        if not manifest.dry_run and (done := await self.repo.revision_by_key(ref.id, manifest.client_key)):
            return await self.stored_result(done)
        plan = await self._plan(ref, manifest)
        if plan.problems:
            await self.refuse(actor, ref, plan)
        if manifest.dry_run:
            return PushResult(revision=None, dry_run=True, files=_results(plan), created_folders=plan.new_folder_paths)
        if not plan.changed:
            return PushResult(revision=await self.repo.newest_revision(ref.id), dry_run=False, files=_results(plan))
        stored = await stored_contents(self.ctx, ref.workspace_id, manifest, plan, staged)
        number = await self.repo.newest_revision(ref.id) + 1
        folder_ids = dict(plan.folder_ids)
        revision = new_revision(ref, number, manifest.message, actor, manifest.client_key)
        changed = len(plan.changed)

        async def write() -> Revision:
            # One transaction: the new folders and the revision are stored together or not at all (D5.1 step 7).
            folder_ids.update(await self.folders.add_folders(ref, actor, plan.new_folders, revision=number))
            versions = [
                NewVersion(planned.path, folder_ids[planned.folder_path], planned.version, stored[planned.path])
                for planned in plan.changed
            ]
            row = await self.repo.add_revision(revision, versions)
            summary = f"r{number} · {changed} file{'s' if changed != 1 else ''} · {_folders_label(plan)}"
            if made := len(plan.new_folders):
                summary += f" · created {made} folder{'s' if made != 1 else ''}"
            self.activity.record(actor, ref.id, "push_files", "files", summary)
            return row

        if await write_or_conflict(self.session, write) is None:  # the same client_key raced in from a retry
            if done := await self.repo.revision_by_key(ref.id, manifest.client_key):
                return await self.stored_result(done)
            raise Conflict(
                "Another push with the same client_key was stored meanwhile; nothing was taken.",
                fix="Pull, then push again with a new client_key.",
            )
        return PushResult(revision=number, dry_run=False, files=_results(plan), created_folders=plan.new_folder_paths)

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
                    f"{self.ctx.settings.mcp_call_max_bytes} per call.",
                    fix="Push larger files with `devhub push`, or send fewer files per call.",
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
            return await self.stored_result(done)
        await self.projects.lock(ref.id)
        if done := await self.repo.revision_by_key(ref.id, data.client_key):  # retry that waited on the lock
            return await self.stored_result(done)
        current = await self.repo.newest_versions(ref.id, data.paths)
        missing = [p for p in data.paths if p not in current or current[p].sha256 is None]
        if missing:
            raise NotFound.of(
                FILES.problem(
                    "not_in_newest",
                    missing[0],
                    paths=", ".join(missing[:10]),
                    verb="is" if len(missing) == 1 else "are",
                )
            )
        number = await self.repo.newest_revision(ref.id) + 1
        await self.repo.add_revision(
            new_revision(ref, number, data.message or "delete", actor, data.client_key),
            [
                NewVersion(path, old.folder_id, old.version + 1, StoredContent(None, 0, old.content_type))
                for path, old in current.items()
            ],
        )
        self.activity.record(
            actor,
            ref.id,
            "delete_files",
            "files",
            f"r{number} · deleted {len(current)} file{'s' if len(current) != 1 else ''}",
        )
        await self.session.commit()
        return PushResult(
            revision=number,
            dry_run=False,
            files=[PushFileResult(path=p, action="update", version=v.version + 1) for p, v in current.items()],
        )

    async def move(self, actor: Actor, project: str, data: MoveIn) -> PushResult:
        return await move_files(self, actor, project, data)

    # ---- helpers --------------------------------------------------------------------------------
    async def _plan(self, ref: ProjectRef, manifest: PushManifest) -> PushPlan:
        items = [PushItem(f.path, f.sha256.lower(), f.size, f.base_version) for f in manifest.files]
        return await self.plan_items(ref, items)

    async def plan_items(self, ref: ProjectRef, items: list[PushItem]) -> PushPlan:
        """The push rules for `items` (a push, or the destinations of a move): the plan or every problem."""
        paths = [i.path for i in items]
        # Every name a pushed path or one of its folders has: the live files that hold one of them (D5.1 step 3).
        keys = {name_key(p) for path in paths for p in [path, *ancestors(path)] if p}
        newest = await self.repo.newest_versions(ref.id, paths)
        ctx = PushContext(
            folders=await self.folders.index(ref.id),
            live=await self.live_paths_by_key(ref.id, sorted(keys)),
            current={p: CurrentFile(v.version, v.sha256) for p, v in newest.items()},
            creates_folders=ref.push_creates_folders,
            role=ref.role,
            max_bytes=self.ctx.settings.max_file_bytes,
            project=ref.name,
        )
        return plan_push(items, ctx)

    async def refuse(self, actor: Actor, ref: ProjectRef, plan: PushPlan, action: str = "push_files") -> None:
        summary = "refused: " + "; ".join(f"{p.subject} ({p.code})" for p in plan.problems[:5])
        await self.activity.record_refusal(actor, ref.id, action, "files", summary)
        count = len(plan.problems)
        if plan.only_stale:
            raise Conflict(
                f"{count} file(s) changed on the server since you read them; nothing was taken.",
                fix="Pull, merge, and push again with the versions you pulled as base_version.",
                problems=plan.problems,
            )
        raise PushRefused(
            plan.refusal_cause(),
            fix="Fix each path as its own fix says, then push again with the same arguments "
            "(the same client_key is fine: nothing was stored).",
            problems=plan.problems,
        )

    async def stored_result(self, revision: Revision) -> PushResult:
        versions = await self.repo.versions_of_revision(revision.id)
        return PushResult(
            revision=revision.number,
            dry_run=False,
            files=[
                PushFileResult(path=v.path, action="add" if v.version == 1 else "update", version=v.version)
                for v in versions
            ],
            created_folders=await self.folders.created_in_revision(revision.project_id, revision.number),
        )


def new_revision(ref: ProjectRef, number: int, message: str, actor: Actor, client_key: str) -> NewRevision:
    return NewRevision(ref.id, number, message, actor.label, actor.user_id, actor.device_id, client_key)


def _results(plan: PushPlan) -> list[PushFileResult]:
    """In path order (code points), the order a retry reads back (D10.17), whatever the order of the manifest."""
    ordered = sorted(plan.files, key=lambda f: f.path)
    return [PushFileResult(path=f.path, action=f.action, version=f.version) for f in ordered]


def _folders_label(plan: PushPlan) -> str:
    folders = sorted({(f.folder_path or "(root)") + "/" for f in plan.changed})
    return ", ".join(folders[:3]) + (" …" if len(folders) > 3 else "")
