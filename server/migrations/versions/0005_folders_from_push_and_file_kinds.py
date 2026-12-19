"""Folders from a push, names that ignore letter case, and the kind of every stored file (plan 005 D3). Additive.

- projects.push_creates_folders (default true: existing projects let pushes create folders, D8).
- folders.path_key and file_versions.path_key: the name key (NFC + casefold) of the path, unique per project for
  folders; folders.created_revision (the push that created a folder, null for explicit folders).
- file_versions.kind, build_files.kind, run_files.kind ('text' | 'archive' | 'binary'); build_files.line_count.

The upgrade stops, changing nothing, when two folders, two live files, or a folder and a live file of one project
share a name key: such data cannot hold the new rule, and a person must choose which name stays. `python -m app.cli
names check` (run by `scripts/prod/update.sh` before a deploy) lists the same clashes without migrating.

Revision ID: 0005
Revises: 0004
"""

import unicodedata

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

KINDS = "kind in ('text', 'archive', 'binary')"
ARCHIVE_NAME = r"\.(zip|7z|rar|gz|tgz)$"
TEXT_NAME = r"\.(txt|log|md|json|csv|xml|ini|yaml|yml|cfg)$"
MAX_LISTED = 50


def _name_key(path: str) -> str:
    """A copy of app.shared.names.name_key: a migration never imports app code, which may change later."""
    return unicodedata.normalize("NFC", path).casefold()


def _clashes(conn: sa.Connection) -> list[str]:
    """Folders (root excluded) and the newest live version of each file path, one key space per project (D3 step 3,
    the rule of app.shared.names.find_name_clashes)."""
    rows = conn.execute(
        sa.text(
            "select p.name, f.path, 'folder' from folders f join projects p on p.id = f.project_id where f.path <> '' "
            "union all "
            "select p.name, v.path, 'file' from (select distinct on (project_id, path) project_id, path, sha256 "
            "from file_versions order by project_id, path, version desc) v join projects p on p.id = v.project_id "
            "where v.sha256 is not null "
            "order by 1, 2, 3"
        )
    ).all()
    first: dict[tuple[str, str], tuple[str, str]] = {}
    found: list[str] = []
    for project, path, kind in rows:
        seen = first.setdefault((project, _name_key(path)), (path, kind))
        if seen != (path, kind):
            found.append(f"{project}: {_label(*seen)} vs {_label(path, kind)}")
    return found


def _label(path: str, kind: str) -> str:
    return f"{path}/ (folder)" if kind == "folder" else f"{path} (file)"


def _backfill_keys(conn: sa.Connection, table: str) -> None:
    rows = conn.execute(sa.text(f"select distinct path from {table}")).all()  # noqa: S608 (fixed table names)
    keyed = [{"path": path, "key": _name_key(path)} for (path,) in rows]
    if keyed:
        conn.execute(sa.text(f"update {table} set path_key = :key where path = :path"), keyed)  # noqa: S608


def upgrade() -> None:
    conn = op.get_bind()
    clashes = _clashes(conn)
    if clashes:
        listed = "\n".join(f"  {c}" for c in clashes[:MAX_LISTED])
        more = f"\n  … and {len(clashes) - MAX_LISTED} more" if len(clashes) > MAX_LISTED else ""
        raise RuntimeError(
            f"{len(clashes)} name(s) clash: they differ only in letter case, or a folder and a file share a name:\n"
            f"{listed}{more}\nRename one of each pair on the web or with devhub, then deploy again. Nothing was changed."
        )

    op.add_column(
        "projects", sa.Column("push_creates_folders", sa.Boolean(), server_default=sa.text("true"), nullable=False)
    )
    op.add_column("folders", sa.Column("path_key", sa.Text(), nullable=True))
    op.add_column("folders", sa.Column("created_revision", sa.Integer(), nullable=True))
    op.add_column("file_versions", sa.Column("path_key", sa.Text(), nullable=True))
    for table in ("file_versions", "build_files", "run_files"):
        op.add_column(table, sa.Column("kind", sa.Text(), server_default="binary", nullable=False))
    op.add_column("build_files", sa.Column("line_count", sa.Integer(), nullable=True))

    _backfill_keys(conn, "folders")
    _backfill_keys(conn, "file_versions")
    # Kinds of rows stored before this plan, a best guess (new files are sniffed): measured text first, then names.
    names = {"archive": ARCHIVE_NAME, "text": TEXT_NAME}
    conn.execute(
        sa.text(
            "update file_versions set kind = case when text_content is not null then 'text' "
            "when lower(path) ~ :archive then 'archive' when lower(path) ~ :text then 'text' else 'binary' end "
            "where sha256 is not null"
        ),
        names,
    )
    conn.execute(
        sa.text(
            "update build_files set kind = case when lower(name) ~ :archive then 'archive' "
            "when lower(name) ~ :text then 'text' else 'binary' end"
        ),
        names,
    )
    conn.execute(
        sa.text(
            "update run_files set kind = case when lower(name) ~ :archive then 'archive' "
            "when is_text then 'text' else 'binary' end"
        ),
        {"archive": ARCHIVE_NAME},
    )

    op.alter_column("folders", "path_key", nullable=False)
    op.alter_column("file_versions", "path_key", nullable=False)
    op.create_unique_constraint(op.f("uq_folders_project_id_path_key"), "folders", ["project_id", "path_key"])
    op.create_index(op.f("ix_file_versions_project_id_path_key"), "file_versions", ["project_id", "path_key"])
    for table in ("file_versions", "build_files", "run_files"):
        op.create_check_constraint(op.f(f"ck_{table}_kind"), table, KINDS)


def downgrade() -> None:
    for table in ("file_versions", "build_files", "run_files"):
        op.drop_constraint(op.f(f"ck_{table}_kind"), table, type_="check")
        op.drop_column(table, "kind")
    op.drop_column("build_files", "line_count")
    op.drop_index(op.f("ix_file_versions_project_id_path_key"), table_name="file_versions")
    op.drop_column("file_versions", "path_key")
    op.drop_constraint(op.f("uq_folders_project_id_path_key"), "folders", type_="unique")
    op.drop_column("folders", "created_revision")
    op.drop_column("folders", "path_key")
    op.drop_column("projects", "push_creates_folders")
