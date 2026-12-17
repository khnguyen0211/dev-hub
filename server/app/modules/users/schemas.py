"""User input and output models (REST contract, plan 003 D4.1)."""

from uuid import UUID

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=1024)


class CurrentDevice(BaseModel):
    id: UUID
    name: str


class MeOut(BaseModel):
    user_id: UUID
    name: str
    email: str
    is_admin: bool
    device: CurrentDevice | None = Field(
        default=None, description="The device the call came from; null for a web session."
    )


class SessionOut(BaseModel):
    """`GET /auth/session`: who is signed in on this browser, or nobody (a 200 either way)."""

    user: MeOut | None = Field(description="The signed-in user; null when signed out or the session ended.")
