"""Cursor pagination: an opaque cursor over a (created_at, id)-like ordering key."""

import base64
import json
from typing import Any

from app.shared.errors import InvalidInput

MAX_PAGE = 200


def clamp_limit(limit: int | None, default: int = 50, maximum: int = MAX_PAGE) -> int:
    if limit is None:
        return default
    return max(1, min(limit, maximum))


def encode_cursor(value: Any) -> str:
    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")


def decode_cursor(cursor: str | None) -> Any:
    if not cursor:
        return None
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        return json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (ValueError, json.JSONDecodeError) as exc:
        raise InvalidInput(
            "The cursor is not valid (it was changed or comes from another list).",
            fix="Ask for the first page again, without a cursor.",
        ) from exc
