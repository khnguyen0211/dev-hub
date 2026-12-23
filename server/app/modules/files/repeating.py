"""A push, move or delete whose client_key has a revision already: the same request again, or another one (ADR 0030).

A revision holds the paths that changed. Of a push the rest was unchanged then, so it is compared with the content each
path had at that revision; what was pushed later does not count.
"""

from typing import TYPE_CHECKING

from app.modules.files.schemas import DeleteIn, MoveIn, PushManifest, PushResult
from app.modules.projects.schemas import ProjectRef
from app.shared.actor import Actor
from app.shared.repeated_key import check_repeat

if TYPE_CHECKING:
    from app.modules.files.service import FilesService


async def first_result(
    service: "FilesService", actor: Actor, ref: ProjectRef, data: PushManifest | MoveIn | DeleteIn
) -> PushResult | None:
    """The result of the first call with this key; None when the key is new; a refusal when it was another request."""
    done = await service.repo.revision_by_key(ref.id, data.client_key)
    if done is None:
        return None
    changed = {v.path: v.sha256 for v in await service.repo.versions_of_revision(done.id)}
    message = data.message
    match data:
        case PushManifest():
            sent = {f.path: f.sha256.lower() for f in data.files}
            rest = [path for path in sent if path not in changed]
            before = await service.repo.contents_at(ref.id, rest, done.number)
            same = sent == {**changed, **before}
        case DeleteIn():
            same = changed == dict.fromkeys(data.paths)
            message = message or "delete"
        case MoveIn():
            left = {path for path, sha256 in changed.items() if sha256 is None}
            same = left == {m.from_path for m in data.moves} and changed.keys() - left == {
                m.to_path for m in data.moves
            }
            message = message or "move"
    equal = {"files": same, "message": done.message == message}
    check_repeat(actor, done.user_id, f"revision r{done.number}", done.actor_label, equal)
    return await service.stored_result(done)
