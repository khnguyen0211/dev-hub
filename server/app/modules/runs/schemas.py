"""Run input and output models, shared by REST routes and MCP tools."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.modules.records.schemas import LogLine
from app.shared.content_kind import ContentKind


class RunMeta(BaseModel):
    name: str = Field(min_length=1, max_length=200, examples=["rc4-bench-run"])
    client_key: str = Field(min_length=8, max_length=100)
    build: str | None = Field(
        default=None, max_length=64, description="Build version under test", examples=["1.4.2-rc4"]
    )
    status: Literal["pass", "fail", "unknown"] = "unknown"
    summary: str = Field(default="", max_length=4000)
    environment: dict[str, str] = Field(default_factory=dict, description="Device, OS, firmware… (≤ 50 keys)")

    @field_validator("environment")
    @classmethod
    def _bounded(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 50 or any(len(k) > 100 or len(v) > 500 for k, v in value.items()):
            raise ValueError("environment has at most 50 keys, keys ≤ 100 and values ≤ 500 characters")
        return value


class RunFileOut(BaseModel):
    name: str
    size: int
    sha256: str
    is_text: bool
    line_count: int | None
    error_count: int
    kind: ContentKind = Field(description="text, archive or binary; only text files are readable on dev-hub")


class RunOut(BaseModel):
    number: int
    name: str
    build: str | None
    build_revision: int | None
    status: Literal["pass", "fail", "unknown"]
    summary: str
    environment: dict[str, str]
    error_count: int
    errors_counted: bool = Field(
        description="True when at least one file is text, so error_count means something; false: shown as –"
    )
    files: list[RunFileOut]
    pushed_by: str
    pulled_by: list[str]
    created_at: datetime


class RunPage(BaseModel):
    runs: list[RunOut]
    next_cursor: str | None


class LogSliceOut(BaseModel):
    run: int
    file: str
    total_lines: int
    from_line: int
    grep: str | None
    lines: list[LogLine]
    next_from_line: int | None
    pushed_by: str
    pushed_at: datetime
