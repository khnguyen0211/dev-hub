# 0025. Never give the number of a deleted run to another run

- Status: Accepted (supersedes one line of 0020: "deleting the newest run frees its number")
- Date: 2026-12-23
- Decided by: owner (plan 009 requirements §9.1, approved 2026-12-23); the design by the agent

## Context
A run is quoted by its number: in a ticket, a chat, a brief, by an agent. The number was `max(number) + 1`, so after the newest run was
deleted the next push got the same number, and an old quote silently pointed at another run (plan 009 I2, reproduced).

## Decision
Each project row holds `last_run_number` (migration 0006). A push takes `max(last_run_number, newest run) + 1` under the project lock and
commits it together with the run. `ProjectsService.take_run_number` is the only writer. A refused or repeated push takes no number.
The migration fills the counter from the runs and from the activity, which still names deleted runs.

## Consequences
- Numbers may have gaps: a gap is a deleted run, and the activity says who deleted it.
- `max` with the newest run keeps the counter right after a rollback, when the old code wrote runs without it.
- To undo it: use `max(number) + 1` again and drop the column.

## Alternatives considered
- Keep a deleted run as a tombstone: every list, count and search would need a filter, for one number.
- A database sequence per project: created and dropped with projects, and it loses numbers when a push is refused.
