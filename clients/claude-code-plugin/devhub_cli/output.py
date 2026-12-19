"""How the CLI prints: readable lines by default, one JSON document on stdout with --json (for agents and
scripts). Notes and progress always go to stderr so stdout stays parseable."""

from __future__ import annotations

import json
import sys
from typing import Any


class Out:
    def __init__(self, as_json: bool) -> None:
        self.as_json = as_json

    def note(self, text: str) -> None:
        print(text, file=sys.stderr)

    def done(self, text: str, data: Any) -> None:
        if self.as_json:
            print(json.dumps(data, indent=2, default=str, ensure_ascii=False))
        else:
            print(text)

    def error(self, text: str, data: dict[str, Any] | None = None) -> None:
        """`error: <first line>` then the rest (fix, problems) on stderr; with --json also one document on stdout."""
        if self.as_json:
            print(json.dumps({"error": text, **(data or {})}, ensure_ascii=False))
        first, *rest = text.splitlines() or [""]
        print("\n".join([f"error: {first}", *rest]), file=sys.stderr)
