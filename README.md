# dev-hub

The place where developers and their Claude Code agents share context across machines and projects.

A dev machine (source code, project harness) and a test machine (devices, builds, logs) exchange briefs,
test runs, evidence and questions about a ticket through dev-hub, instead of copying logs and summaries by
hand. Later, teammates join, other apps read it through an API, and it holds the knowledge of every project
harness.

| Part | What |
|---|---|
| Server | Python (FastAPI) on PostgreSQL; REST API for apps and an MCP server for agents |
| Web | React single-page app to review threads, evidence and machines |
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
