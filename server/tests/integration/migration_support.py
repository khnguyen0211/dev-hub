"""Helpers of the migration tests: alembic against the test database, raw SQL at any schema revision."""

import os
import subprocess
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.integration.conftest import SERVER, TEST_DB


def alembic(*args: str, drops_data: bool = True) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DEVHUB_DATABASE_URL": TEST_DB, "DEVHUB_DOWNGRADE_FORGETS_REMOTE_FILES": "1"}
    if drops_data:
        env["DEVHUB_DOWNGRADE_DROPS_DATA"] = "1"
    else:
        env.pop("DEVHUB_DOWNGRADE_DROPS_DATA", None)
    return subprocess.run(  # noqa: S603  (fixed alembic arguments)
        [sys.executable, "-m", "alembic", *args], cwd=SERVER, env=env, capture_output=True, text=True
    )


async def sql(*statements: str) -> list[list[tuple]]:
    engine = create_async_engine(TEST_DB)
    results = []
    async with engine.begin() as conn:
        for statement in statements:
            result = await conn.execute(text(statement))
            results.append(list(result.all()) if result.returns_rows else [])
    await engine.dispose()
    return results
