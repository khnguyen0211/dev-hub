# 0032. Builds and runs are deleted on the web only

- Status: Accepted (narrows 0020)
- Date: 2026-12-23
- Decided by: owner ordered the fix of OP-11 (2026-12-23); the design by the agent under rule 4

## Context
ADR 0020 let an owner delete builds and runs over REST for the web's context menu. A device token of that owner could do it as well, so
an agent misled by stored text could erase test evidence, which only a backup brings back (OP-11). Deleting a project already needed the web session.

## Decision
`DELETE …/builds/{version}` and `DELETE …/runs/{number}` need the web session of an owner, like deleting a project. A device token is
refused: 403 `forbidden`, `details.reason: "web_session_required"`. `delete_records` is in `WEB_ONLY` (`projects/domain.py`), so no device is
offered the permission.

Deleting or moving **files** stays open to devices: the older versions stay in the history and can be restored.

## Consequences
- A breaking change of two REST endpoints for device tokens. Neither the CLI nor an MCP tool calls them; server 0.5.0.
- Undo: `ActorDep` in the two routes, and the permission out of `WEB_ONLY`.

## Alternatives considered
- A recycle bin for records: the better answer for mistakes of people, too; a feature of its own (retention, plan 001 later).
- A confirmation parameter: an agent fills it in.
