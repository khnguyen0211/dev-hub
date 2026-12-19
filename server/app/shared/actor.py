"""Who is calling: a user, from a web session or from one of their devices (ADR 0011). Services authorize on this."""

from dataclasses import dataclass
from uuid import UUID

from app.shared.errors import Forbidden


def who_label(user_name: str, device_name: str | None) -> str:
    """How a user is shown next to what they did: `An Tran @ dev-pc`, or `An Tran` from the web."""
    return f"{user_name} @ {device_name}" if device_name else user_name


@dataclass(frozen=True, slots=True)
class UserActor:
    """A user (ADR 0011), from a web session (no device) or from a device token (device set).

    Services authorize on the user's role in each project; the device is only a label on what the user does and
    decides nothing but `require_web_session`."""

    user_id: UUID
    workspace_id: UUID
    name: str
    email: str
    is_admin: bool
    device_id: UUID | None = None
    device_name: str | None = None

    @property
    def label(self) -> str:
        return who_label(self.name, self.device_name)

    @property
    def via_device(self) -> bool:
        return self.device_id is not None


def require_web_session(actor: UserActor, action: str) -> None:
    """Web-session-only actions (requirements FR-10) refuse a device token, whatever the user's role."""
    if actor.via_device:
        raise Forbidden(
            f"{action} is done only in a web session, never from a device.",
            fix="Ask the user to sign in to dev-hub in a browser and do it there.",
            details={"reason": "web_session_required"},
        )


Actor = UserActor
