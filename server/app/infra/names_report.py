"""Reads every folder and live file path for `python -m app.cli names check` (plan 005 D5.5).

Plain `text()` queries on `project_id`/`path` columns only, not the ORM models, so the check runs against the schema
before migration 0005 (in `update.sh`, before the new version starts) as well as after it.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.shared.names import Entry

ENTRIES = text(
    "select p.name, f.path, 'folder' from folders f join projects p on p.id = f.project_id "
    "where f.path <> '' and (cast(:project as text) is null or p.name = :project) "
    "union all "
    "select p.name, v.path, 'file' from (select distinct on (project_id, path) project_id, path, sha256 "
    "from file_versions order by project_id, path, version desc) v join projects p on p.id = v.project_id "
    "where v.sha256 is not null and (cast(:project as text) is null or p.name = :project) "
    "order by 1, 2, 3"
)


async def read_entries(engine: AsyncEngine, project: str | None) -> list[Entry]:
    async with engine.connect() as conn:
        rows = (await conn.execute(ENTRIES, {"project": project})).all()
    return [Entry(name, path, kind) for name, path, kind in rows]
