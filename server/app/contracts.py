"""Contract snapshots: the MCP tool list and the REST OpenAPI document, written to contracts/ (rule 6).

  python -m app.contracts write    regenerate contracts/mcp-tools.json and contracts/openapi.json
  python -m app.contracts check    exit 1 and print the differing files when the code no longer matches

Agents on other machines depend on these shapes; a diff here is a contract change (docs/workflow.md §3).
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"


async def _snapshots() -> dict[str, Any]:
    # A placeholder URL: building the app reads settings but never connects for these snapshots.
    os.environ.setdefault("DEVHUB_DATABASE_URL", "postgresql+asyncpg://contracts:unused@localhost/contracts")
    from app.config import Settings
    from app.main import build_context, create_app
    from app.mcp import tools_files, tools_runs
    from app.mcp.server import INSTRUCTIONS, build_mcp

    settings = Settings(public_url="https://devhub.example.com")
    context = build_context(settings)
    app = create_app(context)
    mcp = build_mcp(context)
    tools_files.register(mcp)
    tools_runs.register(mcp)
    tools = sorted(
        (t.model_dump(mode="json", by_alias=True, exclude_none=True) for t in await mcp.list_tools()),
        key=lambda t: t["name"],
    )
    await context.db.dispose()
    # The server's instructions reach every agent at initialize: a contract like the tools (plan 005 D4.3).
    return {"mcp-tools.json": {"instructions": INSTRUCTIONS, "tools": tools}, "openapi.json": app.openapi()}


def _render(value: Any) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    snapshots = asyncio.run(_snapshots())
    if command == "write":
        CONTRACTS.mkdir(exist_ok=True)
        for name, value in snapshots.items():
            (CONTRACTS / name).write_text(_render(value), encoding="utf-8", newline="\n")
        print(f"wrote {', '.join(snapshots)} to {CONTRACTS}")
        return 0
    stale = [
        name
        for name, value in snapshots.items()
        if not (CONTRACTS / name).is_file() or (CONTRACTS / name).read_text(encoding="utf-8") != _render(value)
    ]
    for name in stale:
        print(
            f"contracts/{name} does not match the code: review the change, then run "
            f"`cd server && uv run python -m app.contracts write`"
        )
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
