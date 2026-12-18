"""`insert_or_conflict`: a race inside a larger transaction rolls back only its savepoint (plan 003 A4, A5)."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.infra.db import insert_or_conflict
from app.modules.users.models import User, Workspace
from tests.integration.conftest import TEST_DB


async def test_expected_violation_keeps_the_outer_transaction() -> None:
    engine = create_async_engine(TEST_DB)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    ws = uuid.uuid4()
    async with sessions() as session:
        session.add(Workspace(id=ws, name="w"))
        await session.flush()
        session.add(User(workspace_id=ws, email="an@example.com", display_name="An", password_hash="x"))
        await session.flush()

        async def duplicate() -> User:
            row = User(workspace_id=ws, email="an@example.com", display_name="Other", password_hash="x")
            session.add(row)
            await session.flush()
            return row

        assert await insert_or_conflict(session, duplicate) is None
        session.add(User(workspace_id=ws, email="binh@example.com", display_name="Binh", password_hash="x"))
        await session.commit()  # the outer transaction survived the failed savepoint
        names = (await session.scalars(select(User.display_name).order_by(User.email))).all()
        assert names == ["An", "Binh"]

        async def not_null() -> None:
            session.add(User(workspace_id=ws, email="chi@example.com", display_name=None, password_hash="x"))
            await session.flush()

        with pytest.raises(IntegrityError):
            await insert_or_conflict(session, not_null)
        await session.rollback()
        assert await session.scalar(select(func.count()).select_from(User)) == 2
    await engine.dispose()
