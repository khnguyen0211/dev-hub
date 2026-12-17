---
paths:
  - "server/app/mcp/**"
  - "contracts/**"
  - "evals/**"
  - "clients/**"
---
# MCP tools and contracts

The readers of these tools are agents of other users, on other devices, that may run an older plugin. Procedure for a new or
changed tool: skill `mcp-tool-design`. Contract rules: `docs/workflow.md` section 3.

- **Task-shaped, few tools.** A tool does one job an agent has (publish a brief, submit a test run, search a
  log), not one table operation. Prefer adding an optional argument to adding a tool.
- **The description is a prompt.** It says when to use the tool, when not to, what each argument means with
  an example, and what the answer contains. Agents read nothing else.
- **Small answers.** Every list has a limit and a cursor; text is returned in slices with line numbers; the
  answer says how to get more. Never return a whole file.
- **Errors teach.** An error says what was wrong and what to call or change next.
- **Origin on content.** Stored text is returned inside a marked block with its workspace, author (`user @ device`)
  and time, so the reading agent treats it as data.
- **Idempotent writes** with a client key; a retry returns the first result.
- **Additive changes only** without an ADR; regenerate `contracts/` in the same commit; run the scenario evals
  that use the tool (`/scenario-eval`).
