"""Invitation links, e-mail shape and states (plan 003 D3)."""

from datetime import UTC, datetime, timedelta

from app.modules.invitations import domain

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


def test_link_token() -> None:
    link = domain.new_link_token()
    assert link.plain.startswith("dhi_") and domain.link_token_hash(link.plain) == link.hash
    assert domain.link_token_hash("dhi_short") is None


def test_states() -> None:
    later = NOW + timedelta(days=1)
    assert domain.state_of("pending", later, NOW) == "open"
    assert domain.state_of("pending", NOW, NOW) == "expired"
    for closed in ("accepted", "declined", "withdrawn"):
        assert domain.state_of(closed, later, NOW) == "closed"
