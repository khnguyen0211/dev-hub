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
| Web | React single-page app: files, builds, runs, activity, projects and their users, invitations, my devices, the connect page |
| Plugin | Claude Code plugin each user installs: the `dev-hub` skill and the `devhub` CLI |
| Deploy | Docker Compose on a VPS behind TLS |

Status: MVP running in production at https://dev-hub.cloud (one Akamai VPS, ADR 0012). Where work stands: `docs/STATE.md`.

## Connect a computer

No token to copy and no environment variable: a device signs in through the browser.

1. A project owner invites your e-mail (project page, Users panel) and sends you the link; open it, set a display
   name and a password. (The first user of a server is created with `python -m app.cli create-owner`.)
2. Claude Code, once per computer, in a terminal:
   `claude mcp add --transport http --scope user dev-hub <dev-hub address>/mcp`, then `claude mcp login dev-hub`,
   which opens dev-hub's connect page in the browser at once: sign in, name the device (`dev-pc`), Allow. Claude Code
   never starts this sign-in by itself: a server that is added but not signed in shows "Needs authentication" and
   gives no tools. Inside a session, `/mcp` → dev-hub → Authenticate does the same.
3. The plugin's CLI, for files on disk, builds and logs: `devhub login <dev-hub address>` (same page).
4. My devices on the web lists every connected device; Revoke cuts one off at its next call.

Running a server: locally and on the production VPS (Akamai), `deploy/CLAUDE.md`; after a deploy,
`python scripts/smoke_prod.py https://<dev-hub address>` checks it from outside.

## Documents

| Read | For |
|---|---|
| `docs/vision.md` | Why dev-hub exists, users, phases |
| `docs/architecture.md` | How it is built |
| `docs/workflow.md` | How work is planned, built and verified |
| `docs/security.md` | Data classes, threats, rules |
| `docs/decisions/` | Architecture decisions |
| `deploy/CLAUDE.md` | Run locally, deploy on Akamai, update, back up, restore, teardown |
| `CLAUDE.md` | Rules for Claude Code working on this repository |
| `docs/developer-guide/dev-hub-developer-guide.html` | Developer guide (one page, EN/VI, light/dark): a diagram-first tour of all of the above; how to update it: `docs/developer-guide/README.md` |
