# ruff: noqa: S608, E501  (rows built from the test's own uuids, one statement per line)
"""Migration 0006 (plan 009 D3): the run counter filled from runs and activity, the search vector that always fits, and a
downgrade that keeps every row, so the code of 0005 runs on a database that 0006 has seen."""

import uuid

from tests.integration.migration_support import alembic, sql
from tests.integration.test_migration_0005 import Data

MANY_WORDS = "(select string_agg(md5(n::text), ' ') from generate_series(1, 58000) n)"  # more than one tsvector holds
INDEX = "select indexdef from pg_indexes where indexname = 'ix_file_versions_search'"


def _rows(name: str) -> Data:
    """The rows of `Data` as schema 0005 wants them: the root folder has its name key."""
    data = Data(name)
    data.rows = [
        r.replace(
            "folders (id, project_id, path, created_by)", "folders (id, project_id, path, path_key, created_by)"
        ).replace("', '', 'An Tran')", "', '', '', 'An Tran')")
        for r in data.rows
    ]
    return data


def _run(data: Data, number: int) -> str:
    return f"insert into runs (id, project_id, number, name, status, summary, environment, error_count, actor_label, user_id, client_key) values ('{uuid.uuid4()}', '{data.project}', {number}, 'r{number}', 'pass', '', '{{}}', 0, 'An Tran', '{data.user}', '{uuid.uuid4().hex}')"


def _said(data: Data, action: str, summary: str, outcome: str = "ok") -> str:
    return f"insert into activity (workspace_id, project_id, actor_label, action, kind, summary, outcome) values ('{data.ws}', '{data.project}', 'An Tran', '{action}', 'runs', '{summary}', '{outcome}')"


def _text(data: Data, path: str, content: str) -> str:
    return f"insert into file_versions (id, project_id, path, path_key, folder_id, version, revision_id, revision_number, sha256, size, content_type, kind, text_content) values ('{uuid.uuid4()}', '{data.project}', '{path}', '{path}', '{data.root}', 1, '{data.revision}', 1, '{'a' * 64}', 1, 'text/plain', 'text', {content})"


async def _counters() -> dict[str, int]:
    (rows,) = await sql("select name, last_run_number from projects")
    return {name: number for name, number in rows}


async def test_upgrade_fills_the_counter_and_the_downgrade_keeps_every_row() -> None:
    assert alembic("downgrade", "0005").returncode == 0
    try:
        deleted, kept, empty = _rows("deleted-newest"), _rows("kept"), _rows("empty")
        await sql(
            *deleted.rows,
            *kept.rows,
            *empty.rows,
            *(_run(deleted, n) for n in (1, 2, 3)),
            _said(deleted, "push_run", "#4 bench · no build · pass · 0 error lines"),
            _said(deleted, "delete_run", "#4 bench"),
            _said(deleted, "push_run", "#99 refused", "refused"),
            _said(deleted, "push_files", "#77 is how a message may begin"),
            _run(kept, 2),
            _said(kept, "push_run", "#2 a name with #55 in it · no build · pass · 0 error lines"),
            _text(kept, "notes.md", "'calibration of the motor'"),
        )
        up = alembic("upgrade", "head")
        assert up.returncode == 0, up.stderr
        assert await _counters() == {"deleted-newest": 4, "kept": 2, "empty": 0}
        found = "select path from file_versions where search @@ to_tsquery('simple', 'motor')"
        index, hits = await sql(INDEX, found)
        assert "gin" in index[0][0] and hits == [("notes.md",)]

        await sql(_text(kept, "words.txt", MANY_WORDS))
        down = alembic("downgrade", "0005")
        assert down.returncode == 0, down.stderr
        # What the code of 0005 does: it writes texts and never names the counter.
        await sql(_text(kept, "more-words.txt", MANY_WORDS), _run(kept, 3))
        (runs, files) = await sql("select count(*) from runs", "select count(*) from file_versions")
        assert (runs[0][0], files[0][0]) == (5, 3)

        again = alembic("upgrade", "head")
        assert again.returncode == 0, again.stderr
        assert await _counters() == {"deleted-newest": 4, "kept": 3, "empty": 0}
        index, hits = await sql(INDEX, found)
        assert "gin" in index[0][0] and hits == [("notes.md",)]
    finally:
        back = alembic("upgrade", "head")  # the next tests of this database need it
    assert back.returncode == 0, back.stderr
