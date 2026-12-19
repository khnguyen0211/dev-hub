"""Version check of scripts/check.py (plan 005 D10.23): the server, the web and the image tags carry one number.

`SERVER_VERSION` in `server/app/config.py` is the source; `version` in `server/pyproject.toml` and `web/package.json`,
their lock files (`server/uv.lock`, `web/package-lock.json`) and the tags of `devhub-server:` and `devhub-proxy:` in
`compose.yaml` must equal it. The plugin keeps its own
version (`plugin.json`, D10.24).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SOURCE = "server/app/config.py"


def found_versions(texts: dict[str, str]) -> dict[str, str | None]:
    """Where each number lives → the number found there (None when the line is missing)."""
    def first(pattern: str, text: str) -> str | None:
        match = re.search(pattern, text, re.MULTILINE)
        return match.group(1) if match else None

    compose = texts.get("compose.yaml", "")

    def json_version(name: str, *keys: str) -> str | None:
        try:
            value = json.loads(texts.get(name, "{}"))
            for key in keys:
                value = value.get(key, {})
            return value.get("version") if isinstance(value, dict) else None
        except (ValueError, AttributeError):
            return None

    return {
        f"{SOURCE} SERVER_VERSION": first(r'^SERVER_VERSION = "([^"]+)"', texts.get(SOURCE, "")),
        "server/pyproject.toml version": first(r'^version = "([^"]+)"', texts.get("server/pyproject.toml", "")),
        "web/package.json version": json_version("web/package.json"),
        "server/uv.lock devhub-server version": first(
            r'^name = "devhub-server"\nversion = "([^"]+)"', texts.get("server/uv.lock", "")),
        "web/package-lock.json version": json_version("web/package-lock.json"),
        "web/package-lock.json root package version": json_version("web/package-lock.json", "packages", ""),
        "compose.yaml devhub-server tag": first(r"image: devhub-server:(\S+)", compose),
        "compose.yaml devhub-proxy tag": first(r"image: devhub-proxy:(\S+)", compose),
    }


def check_texts(texts: dict[str, str]) -> list[str]:
    versions = found_versions(texts)
    source = versions[f"{SOURCE} SERVER_VERSION"]
    if source is None:
        return [f"{SOURCE} has no SERVER_VERSION line"]
    return [f"{where} is {got or 'missing'}, {SOURCE} says {source}: give every place the same version"
            for where, got in versions.items() if got != source]


def check_versions(root: Path) -> list[str]:
    names = (SOURCE, "server/pyproject.toml", "server/uv.lock", "web/package.json", "web/package-lock.json",
             "compose.yaml")
    return check_texts({name: (root / name).read_text(encoding="utf-8") for name in names if (root / name).is_file()})
