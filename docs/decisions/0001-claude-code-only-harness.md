# 0001. Build the harness for Claude Code only

- Status: Accepted
- Date: 2026-12-16
- Decided by: owner

## Context

The owner works with Claude Code on every machine. Codex and Cursor read similar files (`AGENTS.md`, their
own skills, rules and hooks folders), but supporting them now would double the harness surface. The owner's
other harnesses (cad-app, fanatec-harness, hiptech-website-v3) were reviewed as references for the owner's
working style, not as templates.

## Decision

- The harness targets Claude Code: `CLAUDE.md`, `.claude/rules`, `.claude/skills`, `.claude/agents`,
  `.claude/hooks`, `.claude/settings.json`, following the official documentation (code.claude.com, checked
  2026-12-16 against Claude Code 2.1.348).
- Rules are written as plain Markdown so another agent could read them later; no Codex or Cursor file is
  created now.
- Shape chosen for this project: `docs/STATE.md` as the single current state (printed by a SessionStart hook,
  also after compaction), a journal in context-packet format, ADRs one per file, plans as a folder of three
  files (`requirements.md`, `tech-design.md`, `tasks.md`, the owner's workflow), a fail-closed guard hook plus
  deny rules, contract snapshots and scenario evals because the users of the product are agents.
- On-disk language is English; the owner is addressed in Vietnamese.

## Consequences

- One set of files to maintain. Adding Codex later means an `AGENTS.md` that points to the same docs and a
  copy of the skills under `.agents/skills`.
- The harness relies on Claude Code features (hook events, `onFailure`, path rules); a breaking change in
  Claude Code needs a harness update.

## Alternatives considered

- Agent-neutral harness from day one (`AGENTS.md` as the source, tool adapters): more files and indirection
  for tools nobody uses yet.
- Copying cad-app's harness: built for a desktop app with token safety rules; dev-hub's risks are contracts
  used by remote agents, an internet-facing server and customer data.
