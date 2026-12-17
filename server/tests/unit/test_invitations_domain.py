"""Invitation links, e-mail shape and states (plan 003 D3)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.invitations import domain
from app.shared.errors import InvalidInput

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


def test_link_token() -> None:
    link = domain.new_link_token()
    assert link.plain.startswith("dhi_") and domain.link_token_hash(link.plain) == link.hash
    assert domain.link_token_hash("dhi_short") is None


def test_email() -> None:
    assert domain.normalize_email(" Binh@Example.COM ") == "binh@example.com"
    for bad in ("", "binh", "binh@", "@example.com", "a b@example.com", "x@" + "a" * 320 + ".com"):
        with pytest.raises(InvalidInput):
            domain.normalize_email(bad)


def test_states() -> None:
    later = NOW + timedelta(days=1)
    assert domain.state_of("pending", later, NOW) == "open"
    assert domain.state_of("pending", NOW, NOW) == "expired"
    for closed in ("accepted", "declined", "withdrawn"):
        assert domain.state_of(closed, later, NOW) == "closed"
