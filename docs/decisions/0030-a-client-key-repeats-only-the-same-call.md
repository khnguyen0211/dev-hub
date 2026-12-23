# 0030. A client_key repeats only the same call of the same user

- Status: Accepted
- Date: 2026-12-23
- Decided by: owner ordered the fix of OP-9 ("sửa 3 issues đó đi", 2026-12-23); the design by the agent under rule 4

## Context
A write from an agent carries a `client_key`, so that a caller who never saw the answer can send it again. The key was unique per project and
kind, and whoever sent a used key got the first record back with a success. Agents invent keys such as `bench-note-1`: when two users sent
different runs with one key, the second got 201 with the first one's run, and their own was lost without a word (shown for runs, OP-9).

## Decision
A used key answers with the first result only when the same user sends the same thing again: from any of their devices, the same fields and
the same contents by SHA-256. Everything else is refused: 409 `conflict`, `details.reason: "client_key_used"`, the fix says to take a new
key, nothing is stored. It holds for pushes, moves, deletes, builds and runs. The rule is in `server/app/shared/repeated_key.py`; what "the same"
means is next to each kind of write (`files/repeating.py`, `records/repeating.py`): of a push also the versions it was based on, since going back
to an old content over a newer version sends the same bytes; of a move also which file went where. The key stays unique per project and kind in the database.

## Consequences
- No schema change; clients that make a key per call (the CLI, the web) see no difference.
- An agent that reuses a key for another content gets a refusal where it got a false success. This is the point of the change, and why
  the server is 0.5.0 and not 0.4.1.
- A repeated upload is read again to compare it: the cost of one hash, only for a key that is already used.
- Two calls that are equal in everything are one call: a delete of a file that was pushed again meanwhile, sent with the key of the first
  delete, answers with the first one. A new action needs a new key, as the skill and the tool descriptions say.
- A run sent again after its build was deleted is refused ("differs (build)"), because the stored run no longer says which build it had. The
  fix in the answer is right: do nothing, it is stored.
- Undo: remove the call of `check_repeat`.

## Alternatives considered
- Unique per user in the database: a migration, and one user's two agents with one key would still lose data.
- Store a digest of the whole request with the record: a new column, empty for every record that exists.
- Ignore the key when the content differs, and store the record: a retry with a changed summary would make a second run without a word.
