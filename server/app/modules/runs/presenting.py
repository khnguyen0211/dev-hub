"""The answer of a run: its files, the build it tested and the devices of other users that pulled it."""

from uuid import UUID

from app.modules.builds.service import BuildsService
from app.modules.devices.service import DevicesService
from app.modules.runs.models import Run
from app.modules.runs.repository import RunsRepository
from app.modules.runs.schemas import RunFileOut, RunOut
from app.modules.users.service import UsersService
from app.shared.actor import who_label
from app.shared.content_kind import ContentKind


class RunPresenter:
    def __init__(
        self, repo: RunsRepository, builds: BuildsService, devices: DevicesService, users: UsersService
    ) -> None:
        self.repo = repo
        self.builds = builds
        self.devices = devices
        self.users = users

    async def out(self, run: Run) -> RunOut:
        files = await self.repo.files_of(run.id)
        build = (await self.builds.versions_by_id({run.build_id})).get(run.build_id) if run.build_id else None
        pulled = await self.pulled_by(run.id)
        return RunOut(
            number=run.number,
            name=run.name,
            build=build.version if build else None,
            build_revision=build.revision_number if build else None,
            status=run.status,
            summary=run.summary,
            environment=run.environment,
            error_count=run.error_count,
            errors_counted=any(f.kind == ContentKind.TEXT for f in files),
            files=[
                RunFileOut(
                    name=f.name,
                    size=f.size,
                    sha256=f.sha256,
                    is_text=f.is_text,
                    line_count=f.line_count,
                    error_count=f.error_count,
                    kind=ContentKind(f.kind),
                )
                for f in files
            ],
            pushed_by=run.actor_label,
            pulled_by=pulled,
            created_at=run.created_at,
        )

    async def pulled_by(self, run_id: UUID) -> list[str]:
        device_ids = await self.repo.pulled_by(run_id)
        if not device_ids:
            return []
        devices = await self.devices.devices_by_ids(device_ids)
        users = await self.users.users_by_ids([d.user_id for d in devices.values()])
        return sorted(who_label(users[d.user_id].name, d.name) for d in devices.values())
