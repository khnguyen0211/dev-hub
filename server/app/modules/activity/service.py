"""Activity: records what actors did (in the caller's transaction) and what was refused (own transaction)."""

import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.activity.repository import ActivityRepository, NewActivity
from app.shared.actor import Actor
from app.shared.paging import clamp_limit, decode_cursor, encode_cursor

log = logging.getLogger("devhub.activity")


@dataclass(frozen=True, slots=True)
class ActivityEntry:
    id: int
    actor: str
    via_device: bool
    action: str
    kind: str
    summary: str
    outcome: str
    created_at: datetime


MAX_MEMBER_DEVICES = 5


@dataclass(slots=True)
class MemberActivity:
    device_ids: list[UUID]
    last_active_at: datetime


class ActivityService:
    def __init__(self, session: AsyncSession, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.session = session
        self.sessions = sessions
        self.repo = ActivityRepository(session)

    def record(self, actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str) -> None:
        """Adds an ok entry to the current transaction; it commits with the action it describes."""
        self.repo.add(_entry(actor, project_id, action, kind, summary, "ok"))

    def record_visitor(
        self, workspace_id: UUID, project_id: UUID, label: str, action: str, kind: str, summary: str
    ) -> None:
        """As `record`, for somebody without a session (an invitation declined from its link)."""
        self.repo.add(NewActivity(workspace_id, project_id, label, None, None, action, kind, summary, "ok"))

    async def record_refusal(self, actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str) -> None:
        """Writes a refused entry in its own transaction, so it survives the caller's rollback.

        The caller's transaction is rolled back first: it is being refused, and it must not hold locks while
        the side transaction writes."""
        await self.session.rollback()
        try:
            async with self.sessions() as side:
                ActivityRepository(side).add(_entry(actor, project_id, action, kind, summary[:1000], "refused"))
                await side.commit()
        except Exception:  # a side effect never hides the refusal itself (architecture principle 5)
            log.exception("could not record a refused action")

    async def list_entries(
        self,
        project_id: UUID,
        who: str | None,
        kind: str | None,
        refused_only: bool,
        cursor: str | None,
        limit: int | None,
    ) -> tuple[list[ActivityEntry], str | None]:
        size = clamp_limit(limit)
        after = decode_cursor(cursor)
        before_id = int(after) if after is not None else None
        rows = await self.repo.page(project_id, who, kind, refused_only, before_id, size + 1)
        entries = [
            ActivityEntry(
                r.id, r.actor_label, r.device_id is not None, r.action, r.kind, r.summary, r.outcome, r.created_at
            )
            for r in rows[:size]
        ]
        return entries, encode_cursor(rows[size - 1].id) if len(rows) > size else None

    async def member_activity(self, project_id: UUID) -> dict[UUID, MemberActivity]:
        """Per user of the project: the devices used in it (at most 5, newest first) and the last time."""
        found: dict[UUID, MemberActivity] = {}
        for user_id, device_id, at in await self.repo.device_use_in_project(project_id):
            entry = found.setdefault(user_id, MemberActivity(device_ids=[], last_active_at=at))
            if device_id is not None and len(entry.device_ids) < MAX_MEMBER_DEVICES:
                entry.device_ids.append(device_id)
        return found

    async def last_project_of_devices(self, device_ids: list[UUID]) -> dict[UUID, UUID]:
        return await self.repo.last_project_of_devices(device_ids)


def _entry(actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str, outcome: str) -> NewActivity:
    return NewActivity(
        workspace_id=actor.workspace_id,
        project_id=project_id,
        actor_label=actor.label,
        device_id=actor.device_id,
        user_id=actor.user_id,
        action=action,
        kind=kind,
        summary=summary,
        outcome=outcome,
    )
