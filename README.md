# dev-hub

The place where users and their Claude Code agents share context across devices and projects.

A project is a folder whose structure its owners set. Each user holds a role in a project, `owner` or `member`,
and agents act with their user's role. From the dev machine a user pushes project files (knowledge, harness,
specs) and builds; from the test machine a user pulls a build, pushes the run's logs, and reads the project files
as they were for that build. No copying by hand. Later, teams join, other apps read it through an API, and it holds
the knowledge of every project harness. Terms: `docs/glossary.md`.

| Part | What |
|---|---|
| Server | Python (FastAPI) on PostgreSQL; REST API for apps and an MCP server for agents |
| Web | React single-page app: files, builds, runs, activity, projects and machines |
| Plugin | Claude Code plugin each machine installs: skills, hooks and the MCP connection |
| Deploy | Docker Compose on a VPS behind TLS |

Status: harness ready, MVP being planned. See `docs/STATE.md`.

## Documents

| Read | For |
|---|---|
| `docs/vision.md` | Why dev-hub exists, users, phases |
| `docs/architecture.md` | How it is built |
| `docs/workflow.md` | How work is planned, built and verified |
| `docs/security.md` | Data classes, threats, rules |
| `docs/decisions/` | Architecture decisions |
| `CLAUDE.md` | Rules for Claude Code working on this repository |

Setup and run instructions are added with the first code (plan 001).
