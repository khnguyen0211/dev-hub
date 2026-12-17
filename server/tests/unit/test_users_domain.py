"""Display names and passwords (plan 003 D3, FR-4)."""

import pytest

from app.modules.identity import domain
from app.shared.errors import InvalidInput


def test_display_name() -> None:
    assert domain.validate_display_name("  Binh Le ") == "Binh Le"
    for bad in ("", "   ", "x" * 81, "bad\nname", "tab\tname"):
        with pytest.raises(InvalidInput):
            domain.validate_display_name(bad)


def test_password_length() -> None:
    domain.validate_password("x" * 12)
    with pytest.raises(InvalidInput):
        domain.validate_password("x" * 11)
