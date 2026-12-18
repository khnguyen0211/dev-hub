"""Queries and rows of the activity module (ADR 0007). Callers pass a project id already checked."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.models import Activity


@dataclass(frozen=True, slots=True)
class NewActivity:
    workspace_id: UUID
    project_id: UUID | None
    actor_label: str
    device_id: UUID | None
    user_id: UUID | None
    action: str
    kind: str
    summary: str
    outcome: str


class ActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def add(self, entry: NewActivity) -> None:
        """Adds the entry to the session's transaction (committed by the caller)."""
        self.session.add(
            Activity(
                workspace_id=entry.workspace_id,
                project_id=entry.project_id,
                actor_label=entry.actor_label,
                device_id=entry.device_id,
                user_id=entry.user_id,
                action=entry.action,
                kind=entry.kind,
                summary=entry.summary,
                outcome=entry.outcome,
            )
        )

    async def page(
        self,
        project_id: UUID,
        who: str | None,
        kind: str | None,
        refused_only: bool,
        before_id: int | None,
        limit: int,
    ) -> list[Activity]:
        """Newest first, at most `limit` rows with an id below `before_id`."""
        query = select(Activity).where(Activity.project_id == project_id)
        if who:
            pattern = who.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            query = query.where(Activity.actor_label.ilike(f"%{pattern}%", escape="\\"))
        if kind:
            query = query.where(Activity.kind == kind)
        if refused_only:
            query = query.where(Activity.outcome == "refused")
        if before_id is not None:
            query = query.where(Activity.id < before_id)
        return list((await self.session.scalars(query.order_by(Activity.id.desc()).limit(limit))).all())

    async def device_use_in_project(self, project_id: UUID) -> list[tuple[UUID, UUID | None, datetime]]:
        """(user, device, newest time) per user and device that acted in the project, newest first."""
        query = (
            select(Activity.user_id, Activity.device_id, func.max(Activity.created_at).label("at"))
            .where(Activity.project_id == project_id, Activity.user_id.is_not(None), Activity.outcome == "ok")
            .group_by(Activity.user_id, Activity.device_id)
            .order_by(func.max(Activity.created_at).desc())
        )
        return [(r.user_id, r.device_id, r.at) for r in (await self.session.execute(query)).all()]

    async def last_project_of_devices(self, device_ids: list[UUID]) -> dict[UUID, UUID]:
        """The project of each device's newest entry that has one."""
        if not device_ids:
            return {}
        query = (
            select(Activity.device_id, Activity.project_id)
            .ext(distinct_on(Activity.device_id))
            .where(Activity.device_id.in_(device_ids), Activity.project_id.is_not(None))
            .order_by(Activity.device_id, Activity.id.desc())
        )
        return {r.device_id: r.project_id for r in (await self.session.execute(query)).all()}
