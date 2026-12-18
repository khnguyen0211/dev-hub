"""Users hold roles; devices, OAuth and invitations replace machines (plan 003, tech design D3, ADR 0011). Breaking.

Kept: projects, folders, files, builds, runs, activity (their text labels stay). Every existing user becomes admin
and owner of every project of their workspace. Dropped (owner, requirements §9.3): machines, their tokens, their
memberships and the "pulled by" history.

Downgrade restores the old tables empty. It refuses while anything exists that it would drop: devices (their
grants and tokens), invitations, or users' roles in projects, none of which can be expressed with machines; a
throwaway database (the integration tests) sets DEVHUB_DOWNGRADE_DROPS_DATA=1.

Revision ID: 0004
Revises: 0003
"""

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

# Rows the downgrade cannot keep; it refuses while any exists (project_members holds the users' roles).
DROPPED_BY_DOWNGRADE = ("devices", "invitations", "project_members")

AUTHORED = ("revisions", "builds", "runs")
NEW_KINDS = "kind in ('files', 'builds', 'runs', 'structure', 'project', 'device', 'users', 'auth')"
OLD_KINDS = "kind in ('files', 'builds', 'runs', 'structure', 'project', 'machine', 'auth')"


def _created_at() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False)


def _fk(table: str, column: str, target: str, ondelete: str = "CASCADE") -> sa.ForeignKeyConstraint:
    name = op.f(f"fk_{table}_{column}_{target.split('.')[0]}")
    return sa.ForeignKeyConstraint([column], [target], name=name, ondelete=ondelete)


def _rekey(table: str, kept: str, old: str, new: str, target: str) -> None:
    """Primary key (kept, old) becomes (kept, new), a reference to `target`. The rows go: they have no new value.
    Dropping the column drops its index and foreign key."""
    op.execute(sa.delete(sa.table(table)))
    op.drop_constraint(op.f(f"pk_{table}"), table, type_="primary")
    op.drop_column(table, old)
    op.add_column(table, sa.Column(new, sa.Uuid(), nullable=False))
    op.create_foreign_key(op.f(f"fk_{table}_{new}_{target}"), table, target, [new], ["id"], ondelete="CASCADE")
    op.create_primary_key(op.f(f"pk_{table}"), table, [kept, new])


def _create_identity_tables() -> None:
    op.create_table(
        "oauth_clients",
        sa.Column("client_id", sa.Text(), nullable=False),
        sa.Column("client_name", sa.Text(), nullable=False),
        sa.Column("redirect_uris", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        _created_at(),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("client_id", name=op.f("pk_oauth_clients")),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        _fk("devices", "user_id", "users.id"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_devices")),
    )
    op.create_index(
        "uq_devices_user_id_name_live",
        "devices",
        ["user_id", "name"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.create_table(
        "oauth_grants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.Text(), nullable=False),
        sa.Column("client_name", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        _fk("oauth_grants", "client_id", "oauth_clients.client_id"),
        _fk("oauth_grants", "device_id", "devices.id"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_oauth_grants")),
    )
    op.create_index(op.f("ix_oauth_grants_client_id"), "oauth_grants", ["client_id"], unique=False)
    op.create_index(
        "uq_oauth_grants_device_id_client_id_live",
        "oauth_grants",
        ["device_id", "client_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.create_table(
        "oauth_tokens",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("prefix", sa.String(length=8), nullable=False),
        sa.Column("grant_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("scopes", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("resource", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("grace_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind in ('access', 'refresh')", name=op.f("ck_oauth_tokens_kind")),
        _fk("oauth_tokens", "grant_id", "oauth_grants.id"),
        sa.PrimaryKeyConstraint("token_hash", name=op.f("pk_oauth_tokens")),
    )
    op.create_index(op.f("ix_oauth_tokens_grant_id"), "oauth_tokens", ["grant_id"], unique=False)
    op.create_table(
        "oauth_requests",
        sa.Column("id_hash", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.Text(), nullable=False),
        sa.Column("redirect_uri", sa.Text(), nullable=False),
        sa.Column("redirect_uri_explicit", sa.Boolean(), nullable=False),
        sa.Column("code_challenge", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=True),
        sa.Column("scopes", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("resource", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        _fk("oauth_requests", "client_id", "oauth_clients.client_id"),
        sa.PrimaryKeyConstraint("id_hash", name=op.f("pk_oauth_requests")),
    )
    op.create_index(op.f("ix_oauth_requests_expires_at"), "oauth_requests", ["expires_at"], unique=False)
    op.create_table(
        "oauth_codes",
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("grant_id", sa.Uuid(), nullable=False),
        sa.Column("redirect_uri", sa.Text(), nullable=False),
        sa.Column("redirect_uri_explicit", sa.Boolean(), nullable=False),
        sa.Column("code_challenge", sa.Text(), nullable=False),
        sa.Column("scopes", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("resource", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        _fk("oauth_codes", "grant_id", "oauth_grants.id"),
        sa.PrimaryKeyConstraint("code_hash", name=op.f("pk_oauth_codes")),
    )
    op.create_index(op.f("ix_oauth_codes_grant_id"), "oauth_codes", ["grant_id"], unique=False)
    op.create_table(
        "invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=True),
        sa.Column("invited_by_name", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("state", sa.Text(), server_default="pending", nullable=False),
        _created_at(),
        sa.Column("link_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role in ('owner', 'member')", name=op.f("ck_invitations_role")),
        sa.CheckConstraint(
            "state in ('pending', 'accepted', 'declined', 'withdrawn')", name=op.f("ck_invitations_state")
        ),
        _fk("invitations", "invited_by", "users.id", "SET NULL"),
        _fk("invitations", "project_id", "projects.id"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitations")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_invitations_token_hash")),
    )
    op.create_index(
        "uq_invitations_project_id_email_pending",
        "invitations",
        ["project_id", "email"],
        unique=True,
        postgresql_where=sa.text("state = 'pending'"),
    )
    op.create_index(
        "ix_invitations_email_pending",
        "invitations",
        ["email"],
        unique=False,
        postgresql_where=sa.text("state = 'pending'"),
    )


def upgrade() -> None:
    op.add_column("users", sa.Column("is_admin", sa.Boolean(), server_default="false", nullable=False))
    op.execute("update users set is_admin = true")
    _create_identity_tables()

    for table in AUTHORED:
        op.add_column(table, sa.Column("user_id", sa.Uuid(), nullable=True))
        op.add_column(table, sa.Column("device_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(
            op.f(f"fk_{table}_user_id_users"), table, "users", ["user_id"], ["id"], ondelete="SET NULL"
        )
        op.create_foreign_key(
            op.f(f"fk_{table}_device_id_devices"), table, "devices", ["device_id"], ["id"], ondelete="SET NULL"
        )
        op.drop_column(table, "machine_id")
    op.add_column("activity", sa.Column("device_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_activity_device_id_devices"), "activity", "devices", ["device_id"], ["id"], ondelete="SET NULL"
    )
    op.drop_column("activity", "machine_id")
    op.create_index("ix_activity_project_user", "activity", ["project_id", "user_id"], unique=False)
    op.drop_constraint(op.f("ck_activity_kind"), "activity", type_="check")
    op.execute("update activity set kind = 'device' where kind = 'machine'")
    op.create_check_constraint(op.f("ck_activity_kind"), "activity", NEW_KINDS)

    # Memberships: machines out, every user of the workspace in as owner (they were all the owner person).
    _rekey("project_members", "project_id", "machine_id", "user_id", "users")
    op.create_index(op.f("ix_project_members_user_id"), "project_members", ["user_id"], unique=False)
    op.execute(
        "insert into project_members (project_id, user_id, role) "
        "select p.id, u.id, 'owner' from projects p join users u on u.workspace_id = p.workspace_id"
    )

    _rekey("run_pulls", "run_id", "machine_id", "device_id", "devices")

    op.drop_table("machine_tokens")
    op.drop_table("machines")


def _create_machine_tables() -> None:
    op.create_table(
        "machines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("workspace_role", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("workspace_role in ('owner', 'member')", name=op.f("ck_machines_workspace_role")),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_machines_workspace_id_workspaces")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_machines")),
        sa.UniqueConstraint("workspace_id", "name", name=op.f("uq_machines_workspace_id_name")),
    )
    op.create_table(
        "machine_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("machine_id", sa.Uuid(), nullable=False),
        sa.Column("prefix", sa.String(length=16), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        _created_at(),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        _fk("machine_tokens", "machine_id", "machines.id"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_machine_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_machine_tokens_token_hash")),
    )
    op.create_index(op.f("ix_machine_tokens_machine_id"), "machine_tokens", ["machine_id"], unique=False)


def downgrade() -> None:
    offline = op.get_context().as_sql
    if not offline and os.environ.get("DEVHUB_DOWNGRADE_DROPS_DATA") != "1":
        bind = op.get_bind()
        count = sa.select(sa.func.count())
        counts = {t: bind.execute(count.select_from(sa.table(t))).scalar() for t in DROPPED_BY_DOWNGRADE}
        if any(counts.values()):
            found = ", ".join(f"{n} {t}" for t, n in counts.items() if n)
            raise RuntimeError(f"Downgrade refused: {found} would be lost (machines cannot hold them).")
    _create_machine_tables()

    _rekey("run_pulls", "run_id", "device_id", "machine_id", "machines")

    _rekey("project_members", "project_id", "user_id", "machine_id", "machines")
    op.create_index(op.f("ix_project_members_machine_id"), "project_members", ["machine_id"], unique=False)

    op.drop_constraint(op.f("ck_activity_kind"), "activity", type_="check")
    op.execute("update activity set kind = 'machine' where kind = 'device'")
    op.execute("update activity set kind = 'project' where kind = 'users'")
    op.create_check_constraint(op.f("ck_activity_kind"), "activity", OLD_KINDS)
    op.drop_index("ix_activity_project_user", table_name="activity")
    for table in ("activity", *AUTHORED):
        op.add_column(table, sa.Column("machine_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(
            op.f(f"fk_{table}_machine_id_machines"), table, "machines", ["machine_id"], ["id"], ondelete="SET NULL"
        )
        op.drop_column(table, "device_id")
    for table in AUTHORED:
        op.drop_column(table, "user_id")

    op.drop_table("invitations")
    op.drop_table("oauth_codes")
    op.drop_table("oauth_requests")
    op.drop_table("oauth_tokens")
    op.drop_table("oauth_grants")
    op.drop_table("devices")
    op.drop_table("oauth_clients")
    op.drop_column("users", "is_admin")
