"""Read models composed from several modules: project summaries, build lists with run stats, the overview."""

from datetime import datetime

from pydantic import BaseModel

from app.modules.builds.schemas import BuildOut
from app.modules.projects.schemas import ProjectOut
from app.modules.runs.schemas import RunOut


class ProjectSummary(BaseModel):
    name: str
    description: str
    role: str
    revision: int
    file_count: int
    build_count: int
    run_count: int
    newest_build: str | None


class BuildDetail(BaseModel):
    build: BuildOut
    runs: list[RunOut]


class LineageRevision(BaseModel):
    number: int
    author: str
    file_count: int
    created_at: datetime


class LineageBuild(BaseModel):
    version: str
    revision: int | None
    created_at: datetime


class LineageRun(BaseModel):
    number: int
    name: str
    build: str | None
    status: str
    error_count: int
    created_at: datetime


class Lineage(BaseModel):
    revisions: list[LineageRevision]
    builds: list[LineageBuild]
    runs: list[LineageRun]


class ReadinessCheck(BaseModel):
    key: str
    state: str  # ok | todo | info
    label: str
    detail: str


class ActivityOut(BaseModel):
    id: int
    actor: str
    via_device: bool
    action: str
    kind: str
    summary: str
    outcome: str
    created_at: datetime


class ActivityPage(BaseModel):
    entries: list[ActivityOut]
    next_cursor: str | None


class OverviewOut(BaseModel):
    project: ProjectOut
    revision: int
    file_count: int
    build_count: int
    run_count: int
    newest_build: str | None
    lineage: Lineage
    readiness: list[ReadinessCheck]
    recent_runs: list[RunOut]
    recent_activity: list[ActivityOut]
