"""Run tables: a run (linked to a build), its files (logs, env, images) and who pulled it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column, uuid_pk


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        UniqueConstraint("project_id", "number"),
        UniqueConstraint("project_id", "client_key"),
        CheckConstraint("status in ('pass', 'fail', 'unknown')", name="status"),
        Index("ix_runs_project_build", "project_id", "build_id"),
    )
    id: Mapped[UUID] = uuid_pk()
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    number: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(Text)
    build_id: Mapped[UUID | None] = mapped_column(ForeignKey("builds.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text, default="")
    environment: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict)
    error_count: Mapped[int] = mapped_column(Integer, default=0)
    actor_label: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    client_key: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()


class RunFile(Base):
    __tablename__ = "run_files"
    __table_args__ = (
        UniqueConstraint("run_id", "name"),
        CheckConstraint("kind in ('text', 'archive', 'binary')", name="kind"),
    )
    id: Mapped[UUID] = uuid_pk()
    run_id: Mapped[UUID] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(BigInteger)
    content_type: Mapped[str] = mapped_column(Text, default="application/octet-stream")
    kind: Mapped[str] = mapped_column(Text, default="binary", server_default="binary")  # shared/content_kind.py
    is_text: Mapped[bool] = mapped_column(Boolean, default=False)  # kind == "text"; answers keep it
    line_count: Mapped[int | None] = mapped_column(Integer)
    error_count: Mapped[int] = mapped_column(Integer, default=0)


class RunPull(Base):
    __tablename__ = "run_pulls"
    run_id: Mapped[UUID] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), primary_key=True)
    device_id: Mapped[UUID] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), primary_key=True)
    pulled_at: Mapped[datetime] = created_at_column()
