"""write_or_conflict / commit_or_conflict (ADR 0007): only the expected violation is a conflict; others raise."""

import asyncio
from typing import Any, cast

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db import FOREIGN_KEY_VIOLATION, UNIQUE_VIOLATION, commit_or_conflict, write_or_conflict


class FakeDriverError(Exception):
    def __init__(self, sqlstate: str) -> None:
        super().__init__(sqlstate)
        self.sqlstate = sqlstate


class FakeSession:
    """Commits succeed or fail with the given SQLSTATE; counts rollbacks."""

    def __init__(self, fail_with: str | None = None) -> None:
        self.fail_with = fail_with
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        if self.fail_with:
            raise IntegrityError("insert", {}, FakeDriverError(self.fail_with))
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


def run(coro: Any) -> Any:
    return asyncio.run(coro)


async def written() -> str:
    return "row"


def test_write_commits_and_returns_the_result() -> None:
    session = FakeSession()
    assert run(write_or_conflict(cast(AsyncSession, session), written)) == "row"
    assert (session.commits, session.rollbacks) == (1, 0)


def test_unique_violation_is_a_conflict() -> None:
    session = FakeSession(UNIQUE_VIOLATION)
    assert run(write_or_conflict(cast(AsyncSession, session), written)) is None
    assert session.rollbacks == 1


def test_other_integrity_errors_are_rolled_back_and_raised() -> None:
    session = FakeSession("23502")  # NOT NULL: a bug, not a race
    with pytest.raises(IntegrityError):
        run(write_or_conflict(cast(AsyncSession, session), written))
    assert session.rollbacks == 1


def test_commit_or_conflict_takes_the_expected_codes() -> None:
    session = FakeSession(FOREIGN_KEY_VIOLATION)
    assert run(commit_or_conflict(cast(AsyncSession, session), (FOREIGN_KEY_VIOLATION,))) is False
    with pytest.raises(IntegrityError):
        run(commit_or_conflict(cast(AsyncSession, FakeSession(FOREIGN_KEY_VIOLATION))))
