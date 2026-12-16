"""PreCompact hook: tell the compaction summary what it must keep.

Stdout on exit 0 becomes instructions for the summary. After compaction the SessionStart hook
(matcher "compact") prints docs/STATE.md again, so the summary carries what STATE does not:
this session's live work.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hooklib import say  # noqa: E402

INSTRUCTIONS = """When you summarize this conversation for dev-hub, keep these, exactly:
1. The owner's requests and decisions in this session, with their own key words quoted (Vietnamese is fine).
2. The active plan folder and task ids, and which tasks are done, in progress, or not started.
3. Every file created or changed, with its path, and whether it is committed (commit hashes).
4. What was verified (command and result) and what was not verified.
5. Decisions taken by the agent that the owner has not reviewed yet.
6. The exact next step: file, task id, command, and any stop point where the owner must decide.
7. Open questions for the owner.
Drop: tool output, search results, dead ends, and anything already written in docs/STATE.md."""


def main() -> int:
    sys.stdin.read()
    say(INSTRUCTIONS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
