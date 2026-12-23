# Roadmap

Phases and their exit criteria: `docs/vision.md`. Current state and next step: `docs/STATE.md`.

## Plans

The status word is copied from the first line of each plan's `requirements.md` (checked by
`scripts/check.py`).

| Plan | Title | Phase | Status |
|---|---|---|---|
| 001 | [MVP: shared project files, builds and runs](../plans/001-mvp-context-exchange/requirements.md) | 1 | In progress |
| 002 | [Remote object storage (R2 first, S3-compatible) with local fallback](../plans/002-object-storage/requirements.md) | 1 | In progress |
| 003 | [Users, project roles, invitations and device sign-in](../plans/003-users-and-agent-sign-in/requirements.md) | 1 | Done |
| 004 | [Deploy dev-hub on one Akamai VPS](../plans/004-deploy-akamai/requirements.md) | 1 | In progress |
| 005 | [Folders from a push, files of builds and runs, project-rooted trees, errors that say why and how](../plans/005-project-trees-and-sub-folders/requirements.md) | 1 | In progress |
| 006 | [Continuous deploy of main to production](../plans/006-continuous-deploy/requirements.md) | 1 | Waiting for owner check |
| 007 | [Daily backups with an encrypted off-site copy](../plans/007-off-site-backups/requirements.md) | 1 | Waiting for owner check |
| 008 | [The mail service (Resend) and the invitation e-mail](../plans/008-invitation-email/requirements.md) | 2 | Waiting for owner check |
| 009 | [Fix the known issues and technical debt, with a safety net](../plans/009-fix-issues-and-technical-debt/requirements.md) | 1 | Waiting for owner check |
| 011 | [The landing page of dev-hub.cloud](../plans/011-landing-page/requirements.md) | 1 | Waiting for owner check |

## Backlog

Items not yet in a plan, by phase. A plan takes items from here.

### Phase 1: MVP, shared project files, builds and runs
- [x] Plan 001: MVP (mockup round 4d, requirements, tech design, tasks).
- [ ] Retention job and blob garbage collection: the owner sets what is kept and how long, a dry run first; a size limit per workspace.
- [ ] OAuth connector (ADR 0006).
- [ ] Resumable uploads; rename of folders and files; realtime web updates.
- [x] Sub-folders from agents (found on production 2026-12-18): plan 005 (ADR 0013).
- [ ] Rename and move folders (plan 005 risk "folders created by typos"; today an owner deletes empty ones). Production
  needed one on 2026-12-21 (`fanatec-core` `Logs` → `Tickets`, done in SQL: `docs/journal/2026-12-21-1110-prod-rename-logs-to-tickets.md`).
- [ ] Idea, not approved (owner 2026-12-21): server instructions and tool docstrings say what to do when the CLI is not
  installed, instead of naming `devhub` commands only (contract change). Notes: `docs/journal/2026-12-21-1200-ideas-mcp-plugin-cli-and-harness-integration.md`.
- [ ] Describe the error envelope (`cause`, `fix`, `details.problems`) in the OpenAPI document (plan 005 risk; the
  web types it by hand in `lib/api.ts`).
- [x] Continuous deploy: plan 006 (ADR 0017). Later: images built by Actions to GHCR when VPS builds get slow.
- [ ] Mockup parts without server data yet: bound folders and storage on Projects, build "pulled by", lineage range
  switch, "N not pulled" counter, translated readiness labels (contract additions, owner decides).
- [ ] CLI checks `min_plugin_version`; code-split the web bundle.
- [x] (plan 009) MCP `list_builds` takes a `version` (one build, also older than the newest 50); the plugin's instructions
  name the CLI's argument forms (plan 005 T14, `agent-user` read).

- [ ] Left by plan 009 (`tasks.md` §4): search beyond the first 1,000,000 characters of a file and reading project text over 2 MB; counting the
  errors and reading the kind of older records again; a limit for the length of one log line; a scan of file contents for secrets; the search
  vector read back after a push; drawing only the rows in sight of a very large tree; numbers over 2,147,483,647 in older arguments answer 500; an automatic runner for the scenario evals.
- [ ] The lineage chart shows only the last 10 characters of a build version, with no sign that it is cut.
- [ ] A login limit that survives a restart; scopes of device tokens (plan 009 §4).

### Phase 2: Team
- [ ] Teams of users given to projects together, audit log, admin screens (users, deactivation), password reset (a later plan).
- [ ] E-mail delivery of invitations: plan 008 (Resend; owner 2026-12-20).
  (Users, project roles and invitations moved to phase 1, plan 003, ADR 0011.)

### Phase 3: External clients
- [ ] Scoped API keys for apps, webhooks, summaries for cad-app.

### Phase 4: Knowledge
- [ ] Index harness knowledge from git repositories; search across projects.
- [ ] Ideas, not approved (owner 2026-12-21, "chỉ tham khảo, chưa triển khai"), from using dev-hub with the
  `fanatec-harness`: an inbox for agents (runs and plans not yet pulled); a ticket key on runs; search across runs
  for an error signature; review from a pushed brief. Notes and open questions (company data on a personal VPS,
  hosting after the Akamai trial): `docs/journal/2026-12-21-1200-ideas-mcp-plugin-cli-and-harness-integration.md`.

- [ ] Ideas, parked (owner 2026-12-23, "ok các idea này cứ để sau đi"): a test request a developer sends with a build
  and a tester answers with a run in a fixed format; the analysis of a ticket pushed as shared context; a recording of
  what led to a failure, from both devices. After plan 009.

### Phase 5: Harness registry
- [ ] Harness templates catalog; fork into a new project.

### Harness
- [ ] After a few weeks of use: review which skills, rules and hooks were used and trim the rest.
