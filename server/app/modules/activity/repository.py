"""Queries and rows of the activity module (ADR 0007). Callers pass a project id already checked."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.models import Activity


@dataclass(frozen=True, slots=True)
class NewActivity:
    workspace_id: UUID
    project_id: UUID | None
    actor_label: str
    machine_id: UUID | None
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
                machine_id=entry.machine_id,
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
        machine: str | None,
        kind: str | None,
        refused_only: bool,
        before_id: int | None,
        limit: int,
    ) -> list[Activity]:
        """Newest first, at most `limit` rows with an id below `before_id`."""
        query = select(Activity).where(Activity.project_id == project_id)
        if machine:
            query = query.where(Activity.actor_label == machine)
        if kind:
            query = query.where(Activity.kind == kind)
        if refused_only:
            query = query.where(Activity.outcome == "refused")
        if before_id is not None:
            query = query.where(Activity.id < before_id)
        return list((await self.session.scalars(query.order_by(Activity.id.desc()).limit(limit))).all())
