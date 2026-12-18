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

**dev-hub is the shared memory of a team's users and their agents.** Every user, from any of their devices
and through any agent session, reads from and writes to it with the role they hold in each project: through an
MCP server (for agents), a REST API (for apps such as cad-app) and a web UI (for users). Terms: `docs/glossary.md`.

Long term it holds everything the owner knows and reuses: context exchanged per ticket, the knowledge of
each project harness, and the harnesses themselves as templates to fork for a new project.

## Users

A **user** is a person; rights come only from the **role** (`owner` or `member`) the user holds in a project.
A user works from **devices** (computers such as the dev machine or the test machine), directly on the web or
through an **agent** (Claude Code) that acts with that user's role. Devices and agents have no rights of their own
(ADR 0011).

| User, typically | Role in the project | Works through | Needs |
|---|---|---|---|
| Developer who creates the project | owner | Web UI; agent on the dev machine | Set the folder structure, invite users, push project files and builds, find causes in runs |
| Tester | member | Web UI; agent on the test machine | Pull builds, push runs with logs, read the project files of the build under test to explain odd behaviour |
| Teammate | owner or member, as invited | Web UI; agents on their devices | Use the same files, builds, runs and knowledge with only the rights given |
| Server admin (the user made at install) | any, per project | Web UI | Server-wide views such as storage status |
| Other apps, e.g. cad-app (phase 3) | — (API key, phase 3) | REST API | Read summaries quickly |

One person may be owner of one project and member of another; the dev machine and the test machine may belong to
the same user or to two users.

## Phases

Each phase ends when its exit criteria hold. A plan outside the current phase waits.

| Phase | Scope | Exit criteria |
|---|---|---|
| **1. MVP: shared project files, builds and runs** | Projects as folders whose structure their owners set (ADR 0005); users with a role per project, invitations by e-mail link, devices connected through the browser (ADR 0011, plan 003); files with revisions and versions, pushed one-way, never deleted by a push; builds (.msi/.exe, SHA-256) and runs (logs, environment) as their own menus, linked run → build → project revision; agents read, search and push text through MCP and move files, builds and logs with the plugin's CLI; remote storage with local fallback (ADR 0008); web UI; Claude Code plugin; deploy on the VPS with Docker | A tester's agent on the test machine explains odd behaviour with the project files as they were for the build under test, and the developer's agent on the dev machine finds the cause from that run's logs, with no copy by hand and no token set by hand |
| 2. Team | Teams of users given to projects together, audit log, admin screens (users, deactivation), e-mail delivery of invitations and password reset | A team joins a project in one step and the admin manages users without the server command line |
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
- Not an identity provider for other systems: users exist to work in dev-hub projects.
- Not a chat app between people, not an issue tracker (Jira stays where tickets live), not a CI system.
- Not a replacement for each project's harness: dev-hub connects them.
