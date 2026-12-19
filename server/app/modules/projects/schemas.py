"""Project input and output models, shared by REST routes and MCP tools."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.projects.domain import Role


@dataclass(frozen=True, slots=True)
class ProjectRef:
    """A project the caller may access, with the caller's role. Returned by ProjectsService.require."""

    id: UUID
    workspace_id: UUID
    name: str
    role: Role
    push_creates_folders: bool  # as `require` read it; decisions under the project lock use `lock_current`


@dataclass(frozen=True, slots=True)
class ProjectInfo:
    """A project's name for another module; knowing it gives no access."""

    id: UUID
    workspace_id: UUID
    name: str


PUSH_CREATES_FOLDERS = (
    "True: a push creates the folders its paths need (they take the file types of their parent); "
    "false: files go into existing folders and only owners add folders"
)
IS_OPEN = "Deprecated since 0.3.0: has no effect; folder creation follows the project's push_creates_folders"


class ProjectIn(BaseModel):
    name: str = Field(max_length=63, examples=["sample-project"])
    description: str = Field(default="", max_length=2000)
    push_creates_folders: bool = Field(default=True, description=PUSH_CREATES_FOLDERS)


class ProjectSettingsIn(BaseModel):
    """The settings a project owner changes (`PATCH /projects/{project}`)."""

    model_config = ConfigDict(extra="forbid")
    push_creates_folders: bool = Field(description=PUSH_CREATES_FOLDERS)


class ProjectOut(BaseModel):
    name: str
    description: str
    role: Literal["owner", "member"]
    permissions: list[str]
    push_creates_folders: bool = Field(description=PUSH_CREATES_FOLDERS)
    created_by: str
    created_at: datetime


class ProjectUserRoleIn(BaseModel):
    role: Literal["owner", "member"]


class ProjectUserOut(BaseModel):
    user_id: UUID
    name: str
    email: str
    role: Literal["owner", "member"]
    devices: list[str] = Field(description="The user's devices that worked in this project, newest first (at most 5)")
    last_active_at: datetime | None = Field(description="The user's newest action in this project")
    is_you: bool


class FolderIn(BaseModel):
    path: str = Field(max_length=400, examples=["bench-notes"])
    description: str = Field(default="", max_length=2000)
    allowed_extensions: list[str] = Field(default_factory=list, max_length=50, examples=[[".md", ".txt"]])
    is_open: bool = Field(default=False, description=IS_OPEN)


class FolderPatch(BaseModel):
    description: str | None = Field(default=None, max_length=2000)
    allowed_extensions: list[str] | None = Field(default=None, max_length=50)
    is_open: bool | None = Field(default=None, description=IS_OPEN)


class FolderOut(BaseModel):
    id: UUID
    path: str
    description: str
    allowed_extensions: list[str]
    is_open: bool = Field(description=IS_OPEN)
    created_revision: int | None = Field(
        default=None, description="The push revision that created this folder; null for a folder made explicitly"
    )
    created_by: str
    created_at: datetime


class StructureIn(BaseModel):
    folders: list[FolderIn] = Field(min_length=1, max_length=2000)
