"""Who is calling: the owner (web session) or a machine (bearer token). Services authorize on this."""

from dataclasses import dataclass
from uuid import UUID

from app.shared.errors import Forbidden


@dataclass(frozen=True, slots=True)
class OwnerUser:
    user_id: UUID
    workspace_id: UUID
    name: str

    @property
    def label(self) -> str:
        return self.name

    @property
    def machine_id(self) -> UUID | None:
        return None


@dataclass(frozen=True, slots=True)
class MachineActor:
    machine_id: UUID
    workspace_id: UUID
    name: str
    workspace_role: str  # "owner" | "member"

    @property
    def label(self) -> str:
        return self.name

    @property
    def user_id(self) -> UUID | None:
        return None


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
        return f"{self.name} @ {self.device_name}" if self.device_name else self.name

    @property
    def via_device(self) -> bool:
        return self.device_id is not None


def require_web_session(actor: UserActor, action: str) -> None:
    """Web-session-only actions (requirements FR-10) refuse a device token, whatever the user's role."""
    if actor.via_device:
        raise Forbidden(
            f"{action} needs the web: sign in to dev-hub in a browser and do it there.",
            {"reason": "web_session_required"},
        )


Actor = OwnerUser | MachineActor
