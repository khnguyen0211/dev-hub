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
            same = await _same_push(service, ref, data, done.number, changed)
        case DeleteIn():
            same = changed == dict.fromkeys(data.paths)
            message = message or "delete"
        case MoveIn():
            sources = [m.from_path for m in data.moves]
            before = await service.repo.contents_at(ref.id, sources, done.number - 1)
            moved = {m.to_path: before[m.from_path][1] for m in data.moves if m.from_path in before}
            same = changed == {**dict.fromkeys(sources), **moved}
            message = message or "move"
    equal = {"files": same, "message": done.message == message}
    check_repeat(actor, done.user_id, f"revision r{done.number}", done.actor_label, equal)
    return await service.stored_result(done)


async def _same_push(
    service: "FilesService", ref: ProjectRef, data: PushManifest, number: int, changed: dict[str, str | None]
) -> bool:
    """Whether revision `number` is what this push stored: the same contents, on the versions they were based on.
    An agent that goes back to an old content over a newer version sends the same bytes, and means another push."""
    sent = {f.path: f for f in data.files}
    then = await service.repo.contents_at(ref.id, list(sent), number)
    if not changed.keys() <= sent.keys() or {p: f.sha256.lower() for p, f in sent.items()} != {
        path: sha256 for path, (_, sha256) in then.items()
    }:
        return False
    before = await service.repo.contents_at(ref.id, list(changed), number - 1)
    for path, file in sent.items():
        version = then[path][0]
        if path in changed:
            old = before.get(path)
            # The version it replaced, or the one it made: somebody who looked first repeats it with that one.
            if file.base_version not in (old[0] if old and old[1] else None, version):
                return False
        elif file.base_version is not None and file.base_version > version:
            return False
    return True
