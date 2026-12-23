"""The answer of a run: its files, the build it tested and the other devices that pulled it."""

from uuid import UUID

from app.modules.builds.service import BuildsService
from app.modules.devices.service import DevicesService
from app.modules.runs.models import Run, RunFile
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
        return (await self.out_many([run]))[0]

    async def out_many(self, runs: list[Run]) -> list[RunOut]:
        """One statement each for the files, builds, pulls, devices and users of all runs (plan 009 D5.8)."""
        ids = [r.id for r in runs]
        files = await self.repo.files_by_run(ids)
        builds = await self.builds.versions_by_id({r.build_id for r in runs if r.build_id})
        pulled = await self._pulled_by(ids)
        result = []
        for run in runs:
            build = builds.get(run.build_id) if run.build_id else None
            tested = (build.version, build.revision_number) if build else (None, None)
            result.append(_run_out(run, files[run.id], tested, pulled[run.id]))
        return result

    async def _pulled_by(self, run_ids: list[UUID]) -> dict[UUID, list[str]]:
        pulls = await self.repo.pulls_by_run(run_ids)
        device_ids = {device_id for found in pulls.values() for device_id in found}
        if not device_ids:
            return {run_id: [] for run_id in run_ids}
        devices = await self.devices.devices_by_ids(list(device_ids))
        users = await self.users.users_by_ids(list({d.user_id for d in devices.values()}))
        labels = {d_id: who_label(users[d.user_id].name, d.name) for d_id, d in devices.items()}
        return {run_id: sorted(labels[d] for d in found if d in labels) for run_id, found in pulls.items()}


def _run_out(run: Run, files: list[RunFile], tested: tuple[str | None, int | None], pulled_by: list[str]) -> RunOut:
    build, build_revision = tested
    return RunOut(
        number=run.number,
        name=run.name,
        build=build,
        build_revision=build_revision,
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
        pulled_by=pulled_by,
        created_at=run.created_at,
    )
