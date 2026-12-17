"""Activity: records what actors did (in the caller's transaction) and what was refused (own transaction)."""

import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.activity.models import Activity
from app.shared.actor import Actor
from app.shared.paging import clamp_limit, decode_cursor, encode_cursor

log = logging.getLogger("devhub.activity")


@dataclass(frozen=True, slots=True)
class ActivityEntry:
    id: int
    actor: str
    is_machine: bool
    action: str
    kind: str
    summary: str
    outcome: str
    created_at: datetime


class ActivityService:
    def __init__(self, session: AsyncSession, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.session = session
        self.sessions = sessions

    def record(self, actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str) -> None:
        """Adds an ok entry to the current transaction; it commits with the action it describes."""
        self.session.add(_entry(actor, project_id, action, kind, summary, "ok"))

    async def record_refusal(self, actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str) -> None:
        """Writes a refused entry in its own transaction, so it survives the caller's rollback.

        The caller's transaction is rolled back first: it is being refused, and it must not hold locks while
        the side transaction writes."""
        await self.session.rollback()
        try:
            async with self.sessions() as side:
                side.add(_entry(actor, project_id, action, kind, summary[:1000], "refused"))
                await side.commit()
        except Exception:  # a side effect never hides the refusal itself (architecture principle 5)
            log.exception("could not record a refused action")

    async def list_entries(
        self,
        project_id: UUID,
        machine: str | None,
        kind: str | None,
        refused_only: bool,
        cursor: str | None,
        limit: int | None,
    ) -> tuple[list[ActivityEntry], str | None]:
        size = clamp_limit(limit)
        query = select(Activity).where(Activity.project_id == project_id)
        if machine:
            query = query.where(Activity.actor_label == machine)
        if kind:
            query = query.where(Activity.kind == kind)
        if refused_only:
            query = query.where(Activity.outcome == "refused")
        after = decode_cursor(cursor)
        if after is not None:
            query = query.where(Activity.id < int(after))
        rows = (await self.session.scalars(query.order_by(Activity.id.desc()).limit(size + 1))).all()
        entries = [
            ActivityEntry(
                r.id, r.actor_label, r.machine_id is not None, r.action, r.kind, r.summary, r.outcome, r.created_at
            )
            for r in rows[:size]
        ]
        return entries, encode_cursor(rows[size - 1].id) if len(rows) > size else None


def _entry(actor: Actor, project_id: UUID | None, action: str, kind: str, summary: str, outcome: str) -> Activity:
    return Activity(
        workspace_id=actor.workspace_id,
        project_id=project_id,
        actor_label=actor.label,
        machine_id=actor.machine_id,
        user_id=actor.user_id,
        action=action,
        kind=kind,
        summary=summary,
        outcome=outcome,
    )
