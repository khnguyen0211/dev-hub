"""Composition root: the process-wide context and the per-request service container.

REST routes and MCP tools both get a `Services` for one database session and call its services, so a rule
is written once (architecture principle 2). A new module adds one property here.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import cached_property

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.infra.db import Database, ping
from app.infra.rate_limit import RateLimits
from app.modules.activity.service import ActivityService
from app.modules.builds.service import BuildsService
from app.modules.devices.service import DevicesService
from app.modules.devices.tokens import TokensService
from app.modules.files.reads import FileReadsService
from app.modules.files.service import FilesService
from app.modules.invitations.service import InvitationsService
from app.modules.mail.service import MailService
from app.modules.oauth.connect import ConnectService
from app.modules.oauth.service import OAuthService
from app.modules.overview.service import OverviewService
from app.modules.projects.folders_service import FoldersService
from app.modules.projects.project_users import ProjectUsersService
from app.modules.projects.service import ProjectsService
from app.modules.records.intake import RecordIntake
from app.modules.records.reading import RecordReader
from app.modules.runs.service import RunsService
from app.modules.storage.service import StorageService
from app.modules.users.service import UsersService
from app.shared.ports import Clock


@dataclass
class AppContext:
    settings: Settings
    db: Database
    storage: StorageService
    clock: Clock
    rate_limits: RateLimits
    mail: MailService  # the one way to send mail: `await ctx.mail.send(message)` (plan 008)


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
    def users(self) -> UsersService:
        return UsersService(self.session, self.ctx, self.activity)

    @cached_property
    def devices(self) -> DevicesService:
        # Projects know devices; the name of a device's last project comes through this lookup (no import cycle).
        return DevicesService(
            self.session, self.ctx, self.activity, lambda user_id, ids: self.projects.names_for(user_id, ids)
        )

    @cached_property
    def tokens(self) -> TokensService:
        return TokensService(self.session, self.ctx, self.devices, self.users)

    @cached_property
    def oauth(self) -> OAuthService:
        return OAuthService(self.session, self.ctx, self.tokens)

    @cached_property
    def connect(self) -> ConnectService:
        return ConnectService(self.session, self.ctx, self.devices, self.tokens, self.projects, self.activity)

    @cached_property
    def projects(self) -> ProjectsService:
        return ProjectsService(self.session, self.activity)

    @cached_property
    def folders(self) -> FoldersService:
        # Files own the file versions; folders ask which live file holds a name through this lookup (no cycle).
        return FoldersService(
            self.session,
            self.projects,
            self.activity,
            lambda project_id, keys: self.files.live_paths_by_key(project_id, keys),
        )

    @cached_property
    def project_users(self) -> ProjectUsersService:
        return ProjectUsersService(self.session, self.projects, self.users, self.devices, self.activity)

    @cached_property
    def invitations(self) -> InvitationsService:
        return InvitationsService(self.session, self.ctx, self.projects, self.project_users, self.users, self.activity)

    @cached_property
    def files(self) -> FilesService:
        # Builds own the build -> revision link; files read it through this lookup (no import cycle).
        return FilesService(
            self.session,
            self.ctx,
            self.projects,
            self.folders,
            self.activity,
            lambda project_id, version: self.builds.revision_of(project_id, version),
        )

    @cached_property
    def file_reads(self) -> FileReadsService:
        return FileReadsService(self.session, self.ctx, self.projects, self.files)

    @cached_property
    def builds(self) -> BuildsService:
        return BuildsService(
            self.session, self.ctx, self.projects, self.files, self.activity, self.records_intake, self.records_reader
        )

    @cached_property
    def records_intake(self) -> RecordIntake:
        return RecordIntake(self.ctx)

    @cached_property
    def records_reader(self) -> RecordReader:
        return RecordReader(self.ctx)

    @cached_property
    def runs(self) -> RunsService:
        return RunsService(
            self.session,
            self.ctx,
            self.projects,
            self.builds,
            self.activity,
            self.devices,
            self.users,
            self.records_intake,
            self.records_reader,
        )

    @cached_property
    def overview(self) -> OverviewService:
        return OverviewService(
            self.session, self.projects, self.project_users, self.files, self.builds, self.runs, self.activity
        )


@asynccontextmanager
async def open_services(ctx: AppContext) -> AsyncIterator[Services]:
    """The services for one database session outside a REST request (MCP, OAuth handlers, background steps)."""
    async with ctx.db.sessions() as session:
        yield Services(ctx, session)
