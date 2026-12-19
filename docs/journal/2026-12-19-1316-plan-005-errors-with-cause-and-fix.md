---
packet: 0
kind: checkpoint
title: Plan 005 G1 and G2, checks before code and every error with its cause and fix
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T13:16+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - server/app/shared/problems.py
  - server/app/shared/errors.py
  - server/app/api/errors.py
  - server/app/mcp/errors.py
  - web/src/components/ui/ErrorText.tsx
  - clients/claude-code-plugin/devhub_cli/http.py
---

## Summary
The owner approved plan 005 for implementation ("good, giờ implementation e2e full plan này"). G1 (T1, commit
92d5c24): the one-place-per-decision checks and the `records` module edges. G2 (T2–T4): the error model of ADR 0014.

## Done
- `shared/problems.py` (`ProblemSpec`, `Problem`, `Catalog`, `COMMON`, `validation_problems`); `AppError(cause, *,
  fix, problems, details)` with `of()`, `message` (cause + fix) and `to_dict()`.
- REST envelope `{code, message, cause, fix, details}` for every handler; validation problems keep `where`.
- `mcp/errors.py`: `code: cause` / `Fix:` / problem lines, at most 20; used by `tool_errors`.
- All 104 raise sites and the OAuth refusals converted; catalogs `projects` (6) and `files` (10, with the new
  `listed_twice` and `invalid_sha256`).
- Web: `ApiError.cause/fix/problems/problemAt`, `ErrorText` in `ErrorState` and in all 11 form notes.
- Plugin: `ApiError.lines()/data()`, output `error:` / `fix:` / problems, `--json` carries them.

## Decisions (agent, tasks.md §3)
I3 the MCP SDK's "Error executing tool <name>: " prefix stays; I4 no 405 under /api (catch-all route); I5 a 500 now
names the real request id (older bug: it said `-`); I6 one `ErrorText` for the web, `error:` for every CLI error.

## Evidence
- Verified: `python scripts/check.py --full` GREEN (22 steps plus integration and builds); server unit 121 passed;
  integration 182 + `test_error_envelope.py` 8 passed; web `error-text.test.tsx` 7 passed; plugin 52 OK;
  `claude plugin validate` passed; mypy: every raise has a fix.
- Not verified: e2e (`scripts/e2e.py`) and the browser look of `ErrorText`: both in T16.

## Next
G3: T5 names and content kind, T6 migration 0005 and `names check`.

## Open questions
- Who runs the read-only production precheck of `tasks.md` §0 (stop point before T17 at the latest).
