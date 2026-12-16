# Vision

## The problem

Work on one project is spread over machines that do not share context:

- The **dev machine** has the source, the project harness (knowledge, skills, rules) and the agent that fixes
  bugs. It does not have the devices, the games or the test logs.
- The **test machine** has the devices, the builds and the evidence (logs, screenshots, videos). It has an
  agent too, but not the source or the reasoning behind a change.

Today the owner carries context between them by hand: copying logs, pasting summaries, re-explaining what a
build changed. It is slow, it loses detail, and it does not scale to teammates or to more projects.

## The vision

**dev-hub is the shared memory of a developer and their agents.** Every machine, every agent session and
later every teammate reads from and writes to it, through an MCP server (for agents), a REST API (for apps
such as cad-app) and a web UI (for people).

Long term it holds everything the owner knows and reuses: context exchanged per ticket, the knowledge of
each project harness, and the harnesses themselves as templates to fork for a new project.

## Users

| User | Uses dev-hub through | Needs |
|---|---|---|
| Owner (developer) | Web UI, Claude Code on the dev machine | See and steer what agents exchange, review evidence |
| Agent on the dev machine (owner) | MCP (Claude Code plugin) | Push project files and builds; pull runs and find causes |
| Agent on the test machine (member) | MCP (Claude Code plugin) | Pull builds; push runs; read the project files of the build under test to explain odd behaviour |
| Teammates (phase 2) | Web UI, MCP | Reference the same context and knowledge |
| Other apps, e.g. cad-app (phase 3) | REST API | Read summaries quickly |

## Phases

Each phase ends when its exit criteria hold. A plan outside the current phase waits.

| Phase | Scope | Exit criteria |
|---|---|---|
| **1. MVP: shared project files, builds and runs** | Projects as folders whose structure the owner sets (ADR 0005); machines take part as owner or member; files with revisions and versions, pushed one-way, never deleted by a push; builds (.msi/.exe, SHA-256) and runs (logs, environment) as their own menus, linked run → build → project revision; agents read, search and push text through MCP and move files, builds and logs with the plugin's CLI, each machine with its own token (ADR 0006); web UI; Claude Code plugin; deploy on the VPS with Docker | The test machine's agent explains odd behaviour with the project files as they were for the build under test, and the dev machine's agent finds the cause from that run's logs, with no copy by hand |
| 2. Team | Users, roles, invitations, per-workspace access, audit log, admin screens | A teammate joins and works on a shared thread with only the rights given |
| 3. External clients | API keys with scopes for apps, webhooks, read summaries (cad-app) | cad-app shows dev-hub data through the public API |
| 4. Knowledge | Index the knowledge of project harnesses (from git), search across projects (full text, then semantic) | An agent in project A finds and cites a fact from project B's harness |
| 5. Harness registry | Catalog of harness templates, fork and adapt a harness into a new project | A new project starts from a template in minutes |

## Principles

- **Agents are first-class users.** MCP tools are designed for agents: few, task-shaped, small answers,
  errors that say what to do next. They are tested by real agents (scenario evals), not only by unit tests.
- **Built to grow.** The MVP is small in scope, never in quality: the data model, the layers and the
  contracts are the ones later phases extend (rule 5 of `CLAUDE.md`).
- **Self-hosted and private.** Customer logs and evidence stay on the owner's server; nothing goes to a third
  party without the owner's decision.
- **Git stays the source of truth for code and harnesses.** dev-hub indexes and serves them; it does not
  replace version control.

## Not goals

- Not a router of work: the MVP does not model tickets or turns (ADR 0003 to ADR 0005).
- Not a chat app between people, not an issue tracker (Jira stays where tickets live), not a CI system.
- Not a replacement for each project's harness: dev-hub connects them.
