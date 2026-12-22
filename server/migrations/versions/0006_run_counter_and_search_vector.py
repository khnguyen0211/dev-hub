"""Run numbers that are never used twice, and a search vector every text fits (plan 009 D3, ADR 0025). Additive.

- projects.last_run_number: the last run number given. Filled from the runs and from the activity, which still names the
  runs deleted before this revision.
- file_search_vector(text): the words of a text; a text with more words than one tsvector holds is indexed by its first
  part (halved until it fits) instead of failing the insert. file_versions.search is computed with it.

The downgrade drops the counter only: the old expression would fail on texts this revision lets in, and the code of 0005
never writes the search column. So an upgrade may meet the function and the expression already in place.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

FUNCTION = """
create or replace function file_search_vector(content text) returns tsvector
language plpgsql immutable parallel safe as $$
declare size integer := 1000000;
begin
  loop
    begin
      return to_tsvector('pg_catalog.simple'::regconfig, left(coalesce(content, ''), size));
    exception when program_limit_exceeded then
      size := size / 2;
      if size < 1000 then return ''::tsvector; end if;
    end;
  end loop;
end $$
"""

# The summary of these entries starts with the server's own "#<number> ", so a run's name cannot fake a number.
FILL_COUNTER = r"""
update projects p set last_run_number = greatest(
  coalesce((select max(r.number) from runs r where r.project_id = p.id), 0),
  coalesce((select max(substring(a.summary from '^#(\d{1,9}) ')::int) from activity a
            where a.project_id = p.id and a.outcome = 'ok' and a.action in ('push_run', 'delete_run')), 0))
"""


def upgrade() -> None:
    op.add_column("projects", sa.Column("last_run_number", sa.Integer(), server_default="0", nullable=False))
    op.get_bind().exec_driver_sql(FILL_COUNTER)
    op.get_bind().exec_driver_sql(FUNCTION)
    op.execute("alter table file_versions alter column search set expression as (file_search_vector(text_content))")


def downgrade() -> None:
    op.drop_column("projects", "last_run_number")
