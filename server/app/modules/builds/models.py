"""Build tables: a build (version, the project revision at publish time) and its files."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column, uuid_pk


class Build(Base):
    __tablename__ = "builds"
    __table_args__ = (UniqueConstraint("project_id", "version"), UniqueConstraint("project_id", "client_key"))
    id: Mapped[UUID] = uuid_pk()
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    version: Mapped[str] = mapped_column(Text)
    revision_number: Mapped[int | None] = mapped_column(Integer)
    git_commit: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str] = mapped_column(Text, default="")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    actor_label: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    client_key: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()


class BuildFile(Base):
    __tablename__ = "build_files"
    __table_args__ = (
        UniqueConstraint("build_id", "name"),
        CheckConstraint("kind in ('text', 'archive', 'binary')", name="kind"),
    )
    id: Mapped[UUID] = uuid_pk()
    build_id: Mapped[UUID] = mapped_column(ForeignKey("builds.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(BigInteger)
    content_type: Mapped[str] = mapped_column(Text, default="application/octet-stream")
    kind: Mapped[str] = mapped_column(Text, default="binary", server_default="binary")  # shared/content_kind.py
    line_count: Mapped[int | None] = mapped_column(Integer)  # text files only
