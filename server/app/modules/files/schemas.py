"""File input and output models, shared by REST routes and MCP tools (tech design D4.1, D4.2)."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.shared.content_kind import ContentKind

Kind = Annotated[
    ContentKind,
    Field(description="What the bytes are: text (read and searched here), archive or binary (downloaded only)"),
]


class PushFileIn(BaseModel):
    path: str = Field(max_length=400, examples=["knowledge/firmware-update-flow.md"])
    sha256: str = Field(min_length=64, max_length=64, description="Lowercase hex SHA-256 of the content")
    size: int = Field(ge=0)
    base_version: int | None = Field(default=None, ge=1, description="Version you changed; null for a new file")


class PushManifest(BaseModel):
    client_key: str = Field(min_length=8, max_length=100, description="Same key on a retry returns the first result")
    message: str = Field(default="", max_length=500)
    dry_run: bool = False
    files: list[PushFileIn] = Field(min_length=1, max_length=2000)


class PushFileResult(BaseModel):
    path: str
    action: Literal["add", "update", "unchanged"]
    version: int | None


class PushResult(BaseModel):
    revision: int | None = Field(
        description="The new revision, the current one when nothing changed, or null on dry run"
    )
    dry_run: bool
    files: list[PushFileResult]
    created_folders: list[str] = Field(
        default_factory=list,
        description="Folders this push created (on a dry run: would create), parents first; empty when none",
    )


class DeleteIn(BaseModel):
    paths: list[str] = Field(min_length=1, max_length=500)
    client_key: str = Field(min_length=8, max_length=100)
    message: str = Field(default="", max_length=500)


class MoveItem(BaseModel):
    from_path: str = Field(min_length=1, max_length=1000, description="The live file to move")
    to_path: str = Field(
        min_length=1, max_length=1000, description="Where it goes (its folder may be new when the project allows it)"
    )


class MoveIn(BaseModel):
    """Moves files to other paths in one revision; each keeps its content and history."""

    moves: list[MoveItem] = Field(min_length=1, max_length=500)
    client_key: str = Field(min_length=8, max_length=100)
    message: str = Field(default="", max_length=500)


class FileEntry(BaseModel):
    path: str
    version: int
    revision: int
    size: int
    sha256: str
    is_text: bool
    kind: Kind
    content_type: str
    pushed_by: str
    pushed_at: datetime


class TreeOut(BaseModel):
    revision: int
    files: list[FileEntry]
    next_cursor: str | None


class FileVersionOut(BaseModel):
    version: int
    revision: int
    deleted: bool
    sha256: str | None
    size: int
    kind: Kind
    pushed_by: str
    pushed_at: datetime


class Line(BaseModel):
    n: int
    text: str


class LinesOut(BaseModel):
    path: str
    version: int
    revision: int
    total_lines: int
    from_line: int
    lines: list[Line]
    next_from_line: int | None
    pushed_by: str
    pushed_at: datetime


class SearchHit(BaseModel):
    path: str
    version: int
    line: int
    text: str


class SearchOut(BaseModel):
    revision: int
    query: str
    hits: list[SearchHit]


class RevisionOut(BaseModel):
    number: int
    message: str
    author: str
    file_count: int
    created_at: datetime
