"""Activity log: every agent and owner action, and every refusal."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column

KINDS = ("files", "builds", "runs", "structure", "project", "device", "users", "auth")


class Activity(Base):
    __tablename__ = "activity"
    __table_args__ = (
        CheckConstraint(
            "kind in ('files', 'builds', 'runs', 'structure', 'project', 'device', 'users', 'auth')", name="kind"
        ),
        CheckConstraint("outcome in ('ok', 'refused')", name="outcome"),
        Index("ix_activity_project_created", "project_id", "created_at"),
        Index("ix_activity_project_user", "project_id", "user_id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id"))
    project_id: Mapped[UUID | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    actor_label: Mapped[str] = mapped_column(Text)
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()
