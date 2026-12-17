"""Blobs: where the durable copy of each stored file is (plan 002, tech design D3). Additive.

Backfill: every blob the existing rows point at is recorded as kept on this disk and due for the remote, so a
hub that already holds files pushes them like any file kept by the fallback.

Revision ID: 0003
Revises: 0002
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "blobs",
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("size", sa.BigInteger(), nullable=False),
        sa.Column("store", sa.String(length=10), nullable=False),
        sa.Column("cached", sa.Boolean(), nullable=False),
        sa.Column("sync_attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("next_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("store in ('local', 'remote')", name=op.f("ck_blobs_store")),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_blobs_workspace_id_workspaces")),
        sa.PrimaryKeyConstraint("workspace_id", "sha256", name=op.f("pk_blobs")),
    )
    op.create_index("ix_blobs_store_next_sync_at", "blobs", ["store", "next_sync_at"], unique=False)
    op.create_index("ix_blobs_store_cached", "blobs", ["store", "cached"], unique=False)
    op.execute(
        """
        insert into blobs (workspace_id, sha256, size, store, cached, sync_attempts, next_sync_at)
        select p.workspace_id, x.sha256, max(x.size), 'local', true, 0, now()
        from (
            select project_id, sha256, size from file_versions where sha256 is not null
            union all
            select b.project_id, bf.sha256, bf.size from build_files bf join builds b on b.id = bf.build_id
            union all
            select r.project_id, rf.sha256, rf.size from run_files rf join runs r on r.id = rf.run_id
        ) x
        join projects p on p.id = x.project_id
        group by p.workspace_id, x.sha256
        on conflict do nothing
        """
    )


def downgrade() -> None:
    # Files kept only in the remote bucket would become unreadable without this table. A throwaway database
    # (the integration tests) sets DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES=1.
    offline = op.get_context().as_sql  # `alembic downgrade --sql` has no database to ask
    remote = (
        0 if offline else op.get_bind().execute(sa.text("select count(*) from blobs where store = 'remote'")).scalar()
    )
    if remote and os.environ.get("DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES") != "1":
        raise RuntimeError(f"{remote} blobs are kept only in the remote store; download them before downgrading.")
    op.drop_index("ix_blobs_store_cached", table_name="blobs")
    op.drop_index("ix_blobs_store_next_sync_at", table_name="blobs")
    op.drop_table("blobs")
