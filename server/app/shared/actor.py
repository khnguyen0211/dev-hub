"""Who is calling: the owner (web session) or a machine (bearer token). Services authorize on this."""

from dataclasses import dataclass
from uuid import UUID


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


Actor = OwnerUser | MachineActor
