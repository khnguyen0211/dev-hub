"""Which code runs (plan 005 FR-16): DEVHUB_COMMIT is empty (unknown) or a git commit; anything else stops the start."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def settings(commit: object) -> Settings:
    return Settings(database_url="postgresql+asyncpg://x/y", commit=commit)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [None, "", "  "])
def test_an_empty_commit_is_unknown(value: object) -> None:
    assert settings(value).commit is None


@pytest.mark.parametrize("value", ["c650089", "b0d5ad3e6f", "0" * 40])
def test_a_git_commit_is_kept(value: str) -> None:
    assert settings(value).commit == value


@pytest.mark.parametrize("value", ["zz12345", "abc", "C650089", "0" * 41, "c650089; rm"])
def test_anything_else_is_refused(value: str) -> None:
    with pytest.raises(ValidationError, match="DEVHUB_COMMIT must be a git commit"):
        settings(value)
