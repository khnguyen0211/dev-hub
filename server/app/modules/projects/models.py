"""Project tables: projects, the role of each user in them (ADR 0011) and folders (the owners' structure)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db import Base, created_at_column, uuid_pk


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("workspace_id", "name"),)
    id: Mapped[UUID] = uuid_pk()
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id"))
    name: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    # A push creates the folders a path needs (plan 005, ADR 0013); off: only owners add folders.
    push_creates_folders: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    last_run_number: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # ADR 0025: never given twice
    created_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (CheckConstraint("role in ('owner', 'member')", name="role"),)
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    role: Mapped[str] = mapped_column(Text)
    added_at: Mapped[datetime] = created_at_column()


class Folder(Base):
    __tablename__ = "folders"
    __table_args__ = (UniqueConstraint("project_id", "path"), UniqueConstraint("project_id", "path_key"))
    id: Mapped[UUID] = uuid_pk()
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(Text)  # '' is the project root
    path_key: Mapped[str] = mapped_column(Text)  # name_key(path): two spellings of one name are one folder
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    allowed_extensions: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list, server_default="{}")
    is_open: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")  # no effect since 0.3.0
    created_revision: Mapped[int | None] = mapped_column(Integer)  # the push that created it; None when explicit
    created_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()
