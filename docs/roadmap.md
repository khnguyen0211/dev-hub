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

## Backlog

Items not yet in a plan, by phase. A plan takes items from here.

### Phase 1: MVP, shared project files, builds and runs
- [x] Plan 001: MVP (mockup round 4d, requirements, tech design, tasks).
- [ ] Retention job and blob garbage collection.
- [ ] OAuth connector (ADR 0006).
- [ ] Resumable uploads; rename of folders and files; realtime web updates.
- [ ] Sub-folders from agents (found on production 2026-12-18; owner: "note lại đi, chưa làm ngay"). `push_files` to
  `Logs/FITS-782/x.md` was refused four times for the owner: a push never creates a folder (ADR 0005), MCP has no tool
  to create one, and the error always says "only an owner adds folders", also to an owner and below an open folder.
  Agent's proposal, owner to decide: (1) error text per role and open state, naming the web Structure dialog and
  `devhub mkdir`; (2) a push below an open folder creates the missing sub-folders, inheriting the parent's
  description and types (behaviour change, contract note); (3) alternative to 2: an MCP tool `create_folder`
  (contract addition); (4) web Path placeholder `Logs/FITS-782`. Recommended: 1 + 2 + 4.
- [ ] Mockup parts without server data yet: bound folders and storage on Projects, build "pulled by", lineage range
  switch, "N not pulled" counter, translated readiness labels (contract additions, owner decides).
- [ ] CLI checks `min_plugin_version`; code-split the web bundle.

### Phase 2: Team
- [ ] Teams of users given to projects together, audit log, admin screens (users, deactivation), e-mail delivery of
  invitations and password reset. (Users, project roles and invitations moved to phase 1, plan 003, ADR 0011.)

### Phase 3: External clients
- [ ] Scoped API keys for apps, webhooks, summaries for cad-app.

### Phase 4: Knowledge
- [ ] Index harness knowledge from git repositories; search across projects.

### Phase 5: Harness registry
- [ ] Harness templates catalog; fork into a new project.

### Harness
- [ ] After a few weeks of use: review which skills, rules and hooks were used and trim the rest.
