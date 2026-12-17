"""Alembic environment: async engine on DEVHUB_DATABASE_URL, metadata from every module's models."""

import asyncio
import os

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.infra.models_registry import metadata

URL = os.environ.get("DEVHUB_DATABASE_URL") or context.config.get_main_option("sqlalchemy.url")


def run_offline() -> None:
    context.configure(url=URL, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def _run(connection) -> None:  # type: ignore[no-untyped-def]
    context.configure(connection=connection, target_metadata=metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    if not URL:
        raise SystemExit("Set DEVHUB_DATABASE_URL before running migrations.")
    engine = create_async_engine(URL)
    async with engine.connect() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
