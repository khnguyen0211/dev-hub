"""Move use case: files change path in one revision, keeping their content and history (ADR 0020).

The destination goes through the same rules as a pushed file (folder, type, name clashes, case, size) by asking
`FilesService.plan_items`; the old path ends in a deletion, the new path gets a version of the same content, so
nothing is read or stored again and no blob changes. Needs the delete permission (an owner): a move removes a path.
"""

from typing import TYPE_CHECKING

from app.infra.db import write_or_conflict
from app.modules.files.models import Revision
from app.modules.files.problems import FILES
from app.modules.files.push_rules import PushItem
from app.modules.files.repository import NewRevision, NewVersion, StoredContent
from app.modules.files.schemas import MoveIn, PushFileResult, PushResult
from app.modules.projects.domain import Permission
from app.shared.actor import Actor
from app.shared.errors import Conflict, NotFound

if TYPE_CHECKING:
    from app.modules.files.service import FilesService


async def move_files(service: "FilesService", actor: Actor, project: str, data: MoveIn) -> PushResult:
    ref = await service.projects.require(actor, project, Permission.DELETE_FILES)
    if done := await service.repo.revision_by_key(ref.id, data.client_key):
        return await service.stored_result(done)
    await service.projects.lock(ref.id)
    if done := await service.repo.revision_by_key(ref.id, data.client_key):  # a retry that waited on the lock
        return await service.stored_result(done)
    sources = await service.repo.newest_versions(ref.id, [m.from_path for m in data.moves], with_text=True)
    missing = [m.from_path for m in data.moves if m.from_path not in sources or sources[m.from_path].sha256 is None]
    if missing:
        raise NotFound.of(
            FILES.problem(
                "not_in_newest",
                missing[0],
                paths=", ".join(missing[:10]),
                verb="is" if len(missing) == 1 else "are",
            )
        )
    same = [
        FILES.problem("move_to_itself", m.from_path, path=m.from_path) for m in data.moves if m.from_path == m.to_path
    ]
    items = [
        PushItem(m.to_path, sources[m.from_path].sha256 or "", sources[m.from_path].size, None) for m in data.moves
    ]
    plan = await service.plan_items(ref, items)
    plan.problems = same + [p for p in plan.problems if p.subject not in {s.subject for s in same}]
    if plan.problems:
        await service.refuse(actor, ref, plan, action="move_files")
    number = await service.repo.newest_revision(ref.id) + 1
    revision = NewRevision(
        ref.id, number, data.message or "move", actor.label, actor.user_id, actor.device_id, data.client_key
    )
    version_of = {f.path: f for f in plan.files}
    folder_ids = dict(plan.folder_ids)

    async def write() -> Revision:
        folder_ids.update(await service.folders.add_folders(ref, actor, plan.new_folders, revision=number))
        versions: list[NewVersion] = []
        for move in data.moves:
            old = sources[move.from_path]
            planned = version_of[move.to_path]
            content = StoredContent(old.sha256, old.size, old.content_type, old.text_content, old.line_count, old.kind)
            versions.append(NewVersion(move.to_path, folder_ids[planned.folder_path], planned.version, content))
            versions.append(
                NewVersion(move.from_path, old.folder_id, old.version + 1, StoredContent(None, 0, old.content_type))
            )
        row = await service.repo.add_revision(revision, versions)
        count = len(data.moves)
        first = data.moves[0]
        label = f"{first.from_path} → {first.to_path}" + (f" and {count - 1} more" if count > 1 else "")
        service.activity.record(actor, ref.id, "move_files", "files", f"r{number} · moved {label}")
        return row

    if await write_or_conflict(service.session, write) is None:  # the same client_key raced in from a retry
        if done := await service.repo.revision_by_key(ref.id, data.client_key):
            return await service.stored_result(done)
        raise Conflict(
            "Another move with the same client_key was stored meanwhile; nothing was taken.",
            fix="Read the tree, then move again with a new client_key.",
        )
    return PushResult(
        revision=number,
        dry_run=False,
        files=[PushFileResult(path=m.to_path, action="add", version=version_of[m.to_path].version) for m in data.moves],
        created_folders=plan.new_folder_paths,
    )
