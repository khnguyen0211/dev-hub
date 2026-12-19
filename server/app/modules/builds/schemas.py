"""Build input and output models, shared by REST routes and MCP tools."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.records.schemas import LogLine
from app.shared.content_kind import ContentKind


class BuildMeta(BaseModel):
    version: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._+-]*$", examples=["1.4.2-rc4"])
    client_key: str = Field(min_length=8, max_length=100)
    git_commit: str | None = Field(default=None, max_length=64, pattern=r"^[0-9a-fA-F]{4,64}$")
    notes: str = Field(default="", max_length=10000)
    revision: int | None = Field(default=None, ge=0, description="Project revision; default the newest")


class BuildFileOut(BaseModel):
    name: str
    size: int
    sha256: str
    kind: ContentKind = Field(description="text, archive or binary; only text files are readable on dev-hub")


class BuildOut(BaseModel):
    version: str
    revision: int | None
    git_commit: str | None
    notes: str
    pinned: bool
    files: list[BuildFileOut]
    published_by: str
    created_at: datetime
    run_count: int = 0
    error_count: int = 0
    failed_runs: int = 0


class BuildFileLinesOut(BaseModel):
    version: str
    file: str
    total_lines: int
    from_line: int
    grep: str | None
    lines: list[LogLine]
    next_from_line: int | None
    published_by: str
    published_at: datetime


class PinIn(BaseModel):
    pinned: bool
