"""Composition root: the process-wide context and the per-request service container.

REST routes and MCP tools both get a `Services` for one database session and call its services, so a rule
is written once (architecture principle 2). A new module adds one property here.
"""

from dataclasses import dataclass
from functools import cached_property

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.infra.db import Database, ping
from app.modules.activity.service import ActivityService
from app.modules.builds.service import BuildsService
from app.modules.files.reads import FileReadsService
from app.modules.files.service import FilesService
from app.modules.identity.limiter import LoginLimiter
from app.modules.identity.service import IdentityService
from app.modules.overview.service import OverviewService
from app.modules.projects.service import ProjectsService
from app.modules.runs.service import RunsService
from app.modules.storage.service import StorageService
from app.shared.ports import Clock


@dataclass
class AppContext:
    settings: Settings
    db: Database
    storage: StorageService
    clock: Clock
    login_limiter: LoginLimiter


class Services:
    def __init__(self, ctx: AppContext, session: AsyncSession) -> None:
        self.ctx = ctx
        self.session = session

    async def ping(self) -> None:
        """Readiness: one round trip to the database (raises when it is down)."""
        await ping(self.session)

    async def release_connection(self) -> None:
        """End the open transaction so the pooled connection is free (before a long upload streams in)."""
        await self.session.rollback()

    @property
    def storage(self) -> StorageService:
        """Process-wide (blob records use their own short transactions), not bound to this session."""
        return self.ctx.storage

    @cached_property
    def activity(self) -> ActivityService:
        return ActivityService(self.session, self.ctx.db.sessions)

    @cached_property
    def identity(self) -> IdentityService:
        return IdentityService(self.session, self.ctx, self.activity)

    @cached_property
    def projects(self) -> ProjectsService:
        return ProjectsService(self.session, self.identity, self.activity)

    @cached_property
    def files(self) -> FilesService:
        # Builds own the build -> revision link; files read it through this lookup (no import cycle).
        return FilesService(
            self.session,
            self.ctx,
            self.projects,
            self.activity,
            lambda project_id, version: self.builds.revision_of(project_id, version),
        )

    @cached_property
    def file_reads(self) -> FileReadsService:
        return FileReadsService(self.session, self.ctx, self.projects, self.files)

    @cached_property
    def builds(self) -> BuildsService:
        return BuildsService(self.session, self.ctx, self.projects, self.files, self.activity)

    @cached_property
    def runs(self) -> RunsService:
        return RunsService(self.session, self.ctx, self.projects, self.builds, self.activity, self.identity)

    @cached_property
    def overview(self) -> OverviewService:
        return OverviewService(self.session, self.projects, self.files, self.builds, self.runs, self.activity)
