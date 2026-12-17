---
kind: checkpoint
thread: plan 003 users, invitations, agent sign-in
date: 2026-12-18 00:49
---

## Summary
The owner began a local test on dev: Claude Code in another terminal connecting to dev-hub, pushing one file, and a
second session reading it back. Two findings came out of it, both handled.

## Decisions
- I39 (agent): Claude Code never starts the OAuth sign-in by itself. A server that is added but has no token stays
  "Needs authentication", and a session opened before `claude mcp add` does not list it at all. Every setup text now
  gives `claude mcp login dev-hub` right after `claude mcp add`.
- I40 (agent): the connect page suggested `dev-hub` as the device name, because Claude Code registers as
  `Claude Code (<MCP server name>)`. A name in parentheses is now taken only from `devhub CLI (<name>)`.

## Done
- Setup texts: `README.md`, `clients/claude-code-plugin/skills/dev-hub/SKILL.md`, `CHANGELOG.md`, `deploy/CLAUDE.md`,
  plan 003 `tasks.md` §2 (commit 460db31).
- `server/app/modules/devices/domain.py` (`CLI_CLIENT`), with unit and integration tests (commit cdb4a9f).

## Evidence
- Verified:
  - The server's 401 and the OAuth discovery chain on `http://localhost:5173`, with curl.
  - `claude mcp get dev-hub` shows user scope and "Needs authentication".
  - The new tests were red before the fix, and `check.py` is GREEN.
- Not verified: the owner's push and read with a real Claude Code (in progress).

## Next
`docs/STATE.md` section Next, step 1 (AC-4: the owner's test in progress).

## Open questions
- Should the OAuth metadata add `none` to `token_endpoint_auth_methods_supported` (D4.2, owner)?
