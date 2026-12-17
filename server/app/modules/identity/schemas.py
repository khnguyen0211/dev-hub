"""Identity input and output models, shared by REST routes and the CLI."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=1024)


class MeOut(BaseModel):
    kind: Literal["user", "machine"]
    name: str
    email: str | None = None
    workspace_role: Literal["owner", "member"]


class MachineIn(BaseModel):
    name: str = Field(max_length=63, examples=["test-pc"])
    workspace_role: Literal["owner", "member"] = "member"


class MachineOut(BaseModel):
    id: UUID
    name: str
    workspace_role: Literal["owner", "member"]
    created_at: datetime
    last_seen_at: datetime | None
    revoked: bool
    token_prefix: str | None


class MachineWithToken(BaseModel):
    machine: MachineOut
    token: str = Field(description="Shown once. Set it as DEVHUB_TOKEN on that machine.")
