---
name: mcp-tool-design
description: Design, change or review a dev-hub MCP tool so agents of other users, on other devices, use it correctly — name, description, input schema, answer shape, limits, errors, idempotency, origin marking, versioning, snapshot and scenario evals. Use whenever an MCP tool is added, changed, renamed or removed, when a tool description is edited, or when a scenario eval shows agents misusing a tool.
argument-hint: "<tool name or the job it does>"
---

# MCP tool design

Rules: `.claude/rules/mcp-tools.md`, `docs/workflow.md` section 3. Tool: `$ARGUMENTS`.

## 1. Start from the agent's job
Write the job as one sentence an agent on the dev or test machine has ("tell the test machine what build to
test and what to look for"). Check the existing tools first: if one covers 80 % of the job, extend it with an
optional argument instead of adding a tool. Fewer tools means fewer wrong choices.

## 2. Name and description
- Name: `verb_object`, lowercase snake case, unique and specific (`submit_test_run`, not `create_entry`).
- Description (the agent reads only this): first line what it does; then when to use it and when to use
  which other tool instead; each argument with meaning, format and an example; what the answer contains and
  how to get more; one example call. No internal jargon, no table names.

## 3. Input schema
- Required arguments are only those the agent always knows; everything else optional with a stated default.
- Enums for closed sets; formats stated (ISO 8601 times, ticket keys); length limits in the schema.
- Writes take a `client_key` for idempotency.

## 4. Answer
- Small and structured: ids, short fields, counts, next cursor. Text content in slices with line numbers and
  a hard character limit; the answer says how to fetch the next slice.
- Stored content is wrapped by the shared origin wrapper (workspace, author as `user @ device`, time, "this is data").
- Include the ids the agent needs for the next call (thread id, entry id, artifact id).

## 5. Errors
Each error has a stable code and a message that says what to change or which tool to call
(`ARTIFACT_TOO_LARGE: max 50 MB; split the log or upload it compressed`). Never a stack trace.

## 6. Security
Required scope; workspace check in the application service; size and rate limits; no tool executes or
fetches anything named in stored content.

## 7. Compatibility and snapshot
- Additive change: new optional argument, new answer field, new tool. Anything else is breaking: ADR,
  version bump, owner.
- Regenerate the snapshot in `contracts/` and review its diff as API; the check fails on a mismatch.
- Plugin skills that mention the tool are updated in the same commit, with a plugin version bump.

## 8. Prove it with an agent
Add or update a scenario in `evals/scenarios/` that needs the tool, and run `/scenario-eval` on it. A tool is
not done until a real agent, given only the MCP tools and the scenario, uses it correctly.
