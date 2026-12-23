"""A client_key that was used before (ADR 0030): a repeat gets the first result, another request is refused.

The key says "this is the same call again", for a caller that never saw the answer. It proves nothing by itself:
agents invent keys such as `bench-note-1`, and two of them meet. So the stored record is compared with what was sent
now, and the answer never lets a caller believe that something was stored that was not.
"""

from uuid import UUID

from app.shared.actor import Actor
from app.shared.errors import Conflict


def check_repeat(actor: Actor, stored_by: UUID | None, record: str, author: str, equal: dict[str, bool]) -> None:
    """Refuses unless the same user sent the same thing. `record` and `author` name what the key stands for; `equal`
    says for each part of the request whether the stored record has it."""
    if stored_by != actor.user_id:
        why = "is of another user"
    elif different := [part for part, same in equal.items() if not same]:
        why = f"differs from this call ({', '.join(different)})"
    else:
        return
    raise Conflict(
        f"This client_key was used before, for {record} by {author}, which {why}; nothing was taken.",
        fix="Send the same call with a new client_key, such as a UUID. If it was only meant to repeat the call that "
        f"stored {record}, do nothing: that is stored.",
        details={"reason": "client_key_used"},
    )
