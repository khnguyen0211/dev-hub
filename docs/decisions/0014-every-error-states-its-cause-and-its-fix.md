# 0014. Every error states its cause and its fix

- Status: Accepted
- Date: 2026-12-19
- Decided by: owner (the principle, 2026-12-19, quoted below); agent (the shape: fields, catalogs, MCP text),
  approved by the owner with plan 005 on 2026-12-19 (requirements §9.1)

## Context

- The owner: "về errors handling, nên nhớ đối tượng chính sử dụng mcp là agents … khi response ra lỗi, cần nói rõ
  ràng và chính xác 2 nội dung. 1 là tại sao lỗi ? nguyên nhân lỗi là gì ? và 2 là cách khắc phục. agent sẽ dựa
  vào messages đó, và re try cho hiệu quả".
- Today an error is `{"error": {code, message, details}}` (`server/app/api/errors.py`), and an MCP error is the text
  `code: message` plus one line per problem (`server/app/mcp/server.py` `tool_errors`). Whether the message says
  how to fix it depends on who wrote it: some do ("…; download it with `devhub pull-run 3`"), some do not, and one
  gave a wrong cause ("only an owner adds folders" to an owner, plan 005 §1). Nothing checks it.
- There are 104 places that raise an application error in `server/app` (counted 2026-12-19).

## Decision

- Every application error carries a **cause** (what is wrong and why, naming the thing) and a **fix** (the next
  step the caller can take now, with the exact value when the server knows it). In code, `AppError(cause, *, fix,
  problems=())`: `fix` is a required keyword, so the type checker refuses an error without one.
- A refusal about several things carries **problems**, each with its own `path`, `code`, cause and fix.
- Reasons are declared once, in **problem catalogs** (`server/app/shared/problems.py` and one
  `server/app/modules/<module>/problems.py` per module): a stable snake_case `code` with a cause template and a fix
  template. A test formats every entry and refuses duplicate codes.
- **REST** (additive): `{"error": {code, message, cause, fix, details}}`; `details.problems[]` items are
  `{path, code, message, fix}` where `message` is the problem's cause. The top-level `message` stays, as cause
  followed by fix, for clients older than 0.3.0, and so does `where` in validation problems (same value as `path`).
  Top-level codes and HTTP statuses do not change.
- **MCP**: the error text is `code: cause`, then `Fix: fix`, then one line per problem
  `- path [code]: cause Fix: fix` (at most 20, then a count).
- **CLI** prints `error:` cause and `fix:` fix, then the problems; the **web** shows the cause and "Fix:" (and a
  field's problem under the field).
- Problem codes are part of the contract: new codes may appear (additive); a code's meaning never changes.
- Server faults have a fix too: retry after the given seconds, or retry once and give the admin the request id.

## Consequences

- An agent can act on any refusal in one step, and the tests and the type checker keep it true for new code.
- All existing errors are rewritten once (plan 005); tests that compare texts change with them.
- Writing an error costs one more sentence; a catalog entry makes repeated reasons consistent across REST, MCP, CLI
  and web.
- Undo: the extra fields can stay unused; `message` still carries everything.

## Alternatives considered

- Free text with the fix inside the message: cannot be checked, drifts (the state before this ADR).
- RFC 9457 problem details (`application/problem+json`): a different envelope, so a breaking change for the web,
  the CLI and agents that read `error`; it can be offered later next to this envelope.
- Cause and fix only for new errors: agents meet old errors as often as new ones, and a rule that is true only
  sometimes cannot be enforced by the type checker.
