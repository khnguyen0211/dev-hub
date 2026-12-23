"""Read models composed from the other modules' services (no tables of its own)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityEntry, ActivityService
from app.modules.builds.schemas import BuildOut
from app.modules.builds.service import BuildsService
from app.modules.files.service import FilesService
from app.modules.overview.schemas import (
    ActivityOut,
    ActivityPage,
    BuildDetail,
    Lineage,
    LineageBuild,
    LineageRevision,
    LineageRun,
    OverviewOut,
    ProjectSummary,
    ReadinessCheck,
)
from app.modules.projects.project_users import ProjectUsersService
from app.modules.projects.schemas import ProjectOut, ProjectRef
from app.modules.projects.service import ProjectsService
from app.modules.runs.service import RunsService
from app.shared.actor import Actor
from app.shared.paging import clamp_limit

LINEAGE_BUILDS = 20
LINEAGE_REVISIONS = 50
LINEAGE_RUNS = 50


class OverviewService:
    def __init__(
        self,
        session: AsyncSession,
        projects: ProjectsService,
        project_users: ProjectUsersService,
        files: FilesService,
        builds: BuildsService,
        runs: RunsService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.projects = projects
        self.project_users = project_users
        self.files = files
        self.builds = builds
        self.runs = runs
        self.activity = activity

    async def project_summaries(self, actor: Actor) -> list[ProjectSummary]:
        return [await self._summary(actor, project) for project in await self.projects.list_visible(actor)]

    async def project_summary(self, actor: Actor, project: str) -> ProjectSummary:
        return await self._summary(actor, await self.projects.get(actor, project))

    async def _summary(self, actor: Actor, project: ProjectOut) -> ProjectSummary:
        ref = await self.projects.require(actor, project.name)
        revision = await self.files.newest_revision(ref.id)
        newest = await self.builds.list_rows(ref, 1)
        return ProjectSummary(
            name=project.name,
            description=project.description,
            role=project.role,
            revision=revision,
            file_count=await self.files.count_at(ref.id, revision),
            build_count=await self.builds.count(ref.id),
            run_count=await self.runs.count(ref.id),
            newest_build=newest[0][1].version if newest else None,
        )

    async def builds_with_stats(
        self, actor: Actor, project: str, limit: int | None, before: str | None = None
    ) -> list[BuildOut]:
        ref = await self.projects.require(actor, project)
        return await self._builds(ref, clamp_limit(limit, default=50), before)

    async def build_with_stats(self, actor: Actor, project: str, version: str) -> BuildOut:
        ref = await self.projects.require(actor, project)
        build = await self.builds.get(actor, project, version)
        stats = (await self.runs.stats_by_build(ref.id)).get(await self.builds.build_id(ref, version), (0, 0, 0))
        build.run_count, build.error_count, build.failed_runs = stats
        return build

    async def build_detail(self, actor: Actor, project: str, version: str) -> BuildDetail:
        build = await self.build_with_stats(actor, project, version)
        runs = await self.runs.list_runs(actor, project, version, None, None, None, 200)
        return BuildDetail(build=build, runs=runs.runs)

    async def activity_page(
        self,
        actor: Actor,
        project: str,
        who: str | None,
        kind: str | None,
        refused_only: bool,
        cursor: str | None,
        limit: int | None,
    ) -> ActivityPage:
        ref = await self.projects.require(actor, project)
        entries, next_cursor = await self.activity.list_entries(ref.id, who, kind, refused_only, cursor, limit)
        return ActivityPage(entries=[_activity(e) for e in entries], next_cursor=next_cursor)

    async def overview(self, actor: Actor, project: str) -> OverviewOut:
        ref = await self.projects.require(actor, project)
        info = await self.projects.get(actor, project)
        revision = await self.files.newest_revision(ref.id)
        builds = await self._builds(ref, LINEAGE_BUILDS)
        run_page = await self.runs.list_runs(actor, project, None, None, None, None, LINEAGE_RUNS)
        revisions = await self.files.recent_revisions(ref.id, LINEAGE_REVISIONS)
        users = await self.project_users.list_users(actor, project)
        activity, _ = await self.activity.list_entries(ref.id, None, None, False, None, 8)
        lineage = Lineage(
            revisions=[
                LineageRevision(number=r.number, author=r.actor_label, file_count=c, created_at=r.created_at)
                for r, c in reversed(revisions)
            ],
            builds=[
                LineageBuild(version=b.version, revision=b.revision, created_at=b.created_at) for b in reversed(builds)
            ],
            runs=[
                LineageRun(
                    number=r.number,
                    name=r.name,
                    build=r.build,
                    status=r.status,
                    error_count=r.error_count,
                    created_at=r.created_at,
                )
                for r in reversed(run_page.runs)
            ],
        )
        return OverviewOut(
            project=info,
            revision=revision,
            file_count=await self.files.count_at(ref.id, revision),
            build_count=await self.builds.count(ref.id),
            run_count=await self.runs.count(ref.id),
            newest_build=builds[0].version if builds else None,
            lineage=lineage,
            readiness=_readiness(revision, builds, len(users) > 1),
            recent_runs=run_page.runs[:5],
            recent_activity=[_activity(e) for e in activity],
        )

    async def _builds(self, ref: ProjectRef, limit: int, before: str | None = None) -> list[BuildOut]:
        stats = await self.runs.stats_by_build(ref.id)
        rows = await self.builds.list_rows(ref, limit, before)
        for build_id, build in rows:
            build.run_count, build.error_count, build.failed_runs = stats.get(build_id, (0, 0, 0))
        return [build for _, build in rows]


def _readiness(revision: int, builds: list[BuildOut], is_shared: bool) -> list[ReadinessCheck]:
    newest = builds[0] if builds else None
    checks = [
        ReadinessCheck(
            key="files",
            state="ok" if revision else "todo",
            label="Project has files",
            detail=f"r{revision}" if revision else "Push files from a connected device",
        ),
        ReadinessCheck(
            key="member",
            state="ok" if is_shared else "todo",
            label="The project is shared",
            detail="Its users read, pull and push runs" if is_shared else "Invite the user who tests the builds",
        ),
        ReadinessCheck(
            key="build",
            state="ok" if newest else "todo",
            label="Newest build records its revision",
            detail=f"{newest.version} → r{newest.revision}" if newest else "Publish a build",
        ),
        ReadinessCheck(
            key="run",
            state="ok" if newest and newest.run_count else "todo",
            label="Newest build has a run",
            detail=f"{newest.run_count} run(s)" if newest and newest.run_count else "Push a run from the test machine",
        ),
    ]
    if newest and newest.revision is not None and revision > newest.revision:
        checks.append(
            ReadinessCheck(
                key="unbuilt",
                state="info",
                label=f"r{revision} is in no build yet",
                detail=f"Runs of {newest.version} still read r{newest.revision}",
            )
        )
    return checks


def _activity(entry: ActivityEntry) -> ActivityOut:
    return ActivityOut(
        id=entry.id,
        actor=entry.actor,
        via_device=entry.via_device,
        action=entry.action,
        kind=entry.kind,
        summary=entry.summary,
        outcome=entry.outcome,
        created_at=entry.created_at,
    )
