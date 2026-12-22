"""Database engine, session factory and the declarative base shared by every module's models."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import datetime
from typing import TypeVar
from uuid import UUID, uuid4

from sqlalchemy import DateTime, MetaData, func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Stable constraint names so Alembic migrations stay deterministic.
NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)
    # Load server defaults (created_at) right after INSERT; async sessions cannot lazy-load them later.
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012  (SQLAlchemy reads this class attribute)


def uuid_pk() -> Mapped[UUID]:
    return mapped_column(primary_key=True, default=uuid4)


def created_at_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Database:
    """Owns the engine; one instance per process (created in the app lifespan)."""

    def __init__(self, url: str) -> None:
        self.engine: AsyncEngine = create_async_engine(url, pool_pre_ping=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.sessions() as session:
            yield session

    async def dispose(self) -> None:
        await self.engine.dispose()


async def ping(session: AsyncSession) -> None:
    """One round trip to the database (readiness probe); raises when it is not reachable."""
    await session.execute(text("select 1"))


T = TypeVar("T")
log = logging.getLogger("devhub.db")

UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"


def _expected(error: IntegrityError, expected: tuple[str, ...]) -> bool:
    """Whether the violation is one the caller handles (by SQLSTATE); logs the constraint either way."""
    code = getattr(error.orig, "sqlstate", None)
    constraint = getattr(getattr(error.orig, "__cause__", None), "constraint_name", None)
    log.info(
        "integrity violation",
        extra={"fields": {"sqlstate": code, "constraint": constraint, "handled": code in expected}},
    )
    return code in expected


async def write_or_conflict(
    session: AsyncSession, write: Callable[[], Awaitable[T]], expected: tuple[str, ...] = (UNIQUE_VIOLATION,)
) -> T | None:
    """Run `write` (repository inserts, which may flush) and commit (ADR 0007).

    On a violation whose SQLSTATE is in `expected` (default: a unique key, i.e. a retry or a parallel request
    inserted the same key first) roll back and return None; the caller reads the winner through its
    repository. Any other integrity error (NOT NULL, CHECK, a foreign key) is a bug or a different conflict:
    it is rolled back and raised, and the API answers it as before.
    """
    try:
        result = await write()
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        if _expected(error, expected):
            return None
        raise
    return result


async def commit_or_conflict(session: AsyncSession, expected: tuple[str, ...] = (UNIQUE_VIOLATION,)) -> bool:
    """Commit; on a violation whose SQLSTATE is in `expected` roll back and return False, on any other raise.

    Statements stay in repositories; the transaction stays in the service.
    """
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        if _expected(error, expected):
            return False
        raise
    return True


async def insert_or_conflict(
    session: AsyncSession, write: Callable[[], Awaitable[T]], expected: tuple[str, ...] = (UNIQUE_VIOLATION,)
) -> T | None:
    """In the caller's transaction: run `write` inside a SAVEPOINT and never commit (plan 003, rule A4).

    For composable steps of a larger use case (create a user while joining, reuse a device while allowing). On a
    violation whose SQLSTATE is in `expected` only the savepoint is rolled back and None is returned: the caller
    re-reads the winner and the outer transaction goes on. Any other integrity error rolls back the savepoint and
    is raised.
    """
    savepoint = await session.begin_nested()
    try:
        result = await write()
        await savepoint.commit()  # releases the savepoint; the outer transaction stays open
    except IntegrityError as error:
        await savepoint.rollback()
        if _expected(error, expected):
            return None
        raise
    return result
