"""Invitation models: the REST contract (plan 003 D4.1). A link is in an answer only when it was just made."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.shared.ports import MailStatus

RoleName = Literal["owner", "member"]


class InvitationIn(BaseModel):
    email: str = Field(max_length=320, examples=["binh@example.com"])
    role: RoleName


class InvitationOut(BaseModel):
    id: UUID
    email: str
    role: RoleName
    invited_by: str
    created_at: datetime
    expires_at: datetime = Field(description="A pending invitation past this time needs a new link")


class InvitationWithLink(BaseModel):
    invitation: InvitationOut
    link: str = Field(description="Shown once: only its hash is kept. Send it to the invited user yourself.")
    mail_status: MailStatus = Field(
        description="What happened to the invitation e-mail: `sent`, `failed` (the invitation and link exist anyway) "
        "or `off` (this server sends no mail)."
    )


class MyInvitationOut(BaseModel):
    id: UUID
    project: str
    project_users: int
    invited_by: str
    role: RoleName
    expires_at: datetime


class JoinPreviewOut(BaseModel):
    project: str
    invited_by: str
    email: str
    role: RoleName
    expires_at: datetime
    state: Literal["open", "expired", "closed"]
    has_user: bool = Field(description="A user with this e-mail exists: sign in to accept instead of joining")


class JoinIn(BaseModel):
    display_name: str = Field(max_length=200, description="1 to 80 characters")
    password: str = Field(max_length=1024, description="At least 12 characters")
