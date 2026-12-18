"""Device models: the REST contract (plan 003 D4.1) and the plain values other modules get."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.shared.actor import UserActor


class DeviceOut(BaseModel):
    id: UUID
    name: str
    clients: list[str] = Field(description="Names the connected clients registered with, e.g. Claude Code")
    created_at: datetime
    last_used_at: datetime | None
    last_project: str | None = Field(description="The newest project this device worked in that you can still open")
    expires_at: datetime | None = Field(
        description="When the device must connect again if it is not used before; null when it has no live token"
    )
    is_current: bool = Field(description="The call came from this device")


@dataclass(frozen=True, slots=True)
class DeviceRef:
    """What another module may know of a device."""

    id: UUID
    user_id: UUID
    name: str


@dataclass(frozen=True, slots=True)
class TokenPair:
    """New tokens in clear, handed to the client once and never stored."""

    access: str
    refresh: str
    expires_in: int
    scopes: list[str]


@dataclass(frozen=True, slots=True)
class StoredToken:
    """A known token of a live grant (the hash matched)."""

    grant_id: UUID
    client_id: str
    scopes: list[str]
    resource: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class LiveAccess:
    """A usable access token and the user it acts for."""

    token: StoredToken
    actor: UserActor
