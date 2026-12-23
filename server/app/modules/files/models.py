"""File tables: revisions (one per accepted push) and file versions (sha256 NULL marks a deletion)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, Computed, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column, uuid_pk


class Revision(Base):
    __tablename__ = "revisions"
    __table_args__ = (UniqueConstraint("project_id", "number"), UniqueConstraint("project_id", "client_key"))
    id: Mapped[UUID] = uuid_pk()
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    number: Mapped[int] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(Text, default="")
    actor_label: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    client_key: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()


class FileVersion(Base):
    __tablename__ = "file_versions"
    __table_args__ = (
        UniqueConstraint("project_id", "path", "version"),
        Index("ix_file_versions_project_revision", "project_id", "revision_number"),
        Index("ix_file_versions_search", "search", postgresql_using="gin"),
        Index(None, "project_id", "path_key"),
        CheckConstraint("kind in ('text', 'archive', 'binary')", name="kind"),
    )
    id: Mapped[UUID] = uuid_pk()
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(Text)
    path_key: Mapped[str] = mapped_column(Text)  # name_key(path)
    folder_id: Mapped[UUID] = mapped_column(ForeignKey("folders.id"))
    version: Mapped[int] = mapped_column(Integer)
    revision_id: Mapped[UUID] = mapped_column(ForeignKey("revisions.id", ondelete="CASCADE"))
    revision_number: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str | None] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(BigInteger, default=0)
    content_type: Mapped[str] = mapped_column(Text, default="application/octet-stream")
    kind: Mapped[str] = mapped_column(Text, default="binary", server_default="binary")  # shared/content_kind.py
    # Never loaded by accident (plan 009 D3.4): a query that needs the text says `undefer(FileVersion.text_content)`.
    text_content: Mapped[str | None] = mapped_column(Text, deferred=True, deferred_raiseload=True)
    line_count: Mapped[int | None] = mapped_column(Integer)
    # The function of migration 0006: a text with more words than a tsvector holds is indexed by its first part.
    search: Mapped[str | None] = mapped_column(
        TSVECTOR, Computed("file_search_vector(text_content)", persisted=True), deferred=True, deferred_raiseload=True
    )
    created_at: Mapped[datetime] = created_at_column()
