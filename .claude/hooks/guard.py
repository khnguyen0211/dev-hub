"""PreToolUse guard. Configured with onFailure "block": any crash denies the call.

Reads the tool call from stdin, applies guard_rules.check and answers deny or ask in the JSON
format of Claude Code; prints nothing when it has no objection.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guard_rules import check  # noqa: E402
from hooklib import config, emit, project_root, read_input  # noqa: E402


def main() -> int:
    data = read_input()
    asks = tuple(config(project_root(), "guard").get("ask_commands") or ())
    decision = check(str(data.get("tool_name", "")), data.get("tool_input") or {}, asks)
    if decision is None:
        return 0
    emit({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision.kind,
        "permissionDecisionReason": f"Guard: {decision.reason}",
    }})
    return 0


if __name__ == "__main__":
    sys.exit(main())
