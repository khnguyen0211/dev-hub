"""Storage table (plan 002, tech design D3): where the durable copy of each blob is, and its sync state."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column


class Blob(Base):
    __tablename__ = "blobs"
    __table_args__ = (
        CheckConstraint("store in ('local', 'remote')", name="store"),
        Index("ix_blobs_store_next_sync_at", "store", "next_sync_at"),
        Index("ix_blobs_store_cached", "store", "cached"),
    )
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id"), primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    size: Mapped[int] = mapped_column(BigInteger)
    # "local": only this disk has it (no remote, or waiting for it); "remote": the bucket has a verified copy.
    store: Mapped[str] = mapped_column(String(10))
    cached: Mapped[bool] = mapped_column(Boolean, default=True)  # a local copy exists
    sync_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    next_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_column()
