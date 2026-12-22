"""The server's comparison of names, kept here as well: the plugin never imports server code."""

from __future__ import annotations

import unicodedata


def name_key(name: str) -> str:
    """As in the server's `shared/names.py`: letter case ignored, Unicode normalized."""
    return unicodedata.normalize("NFC", name).casefold()
