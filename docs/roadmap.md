# Roadmap

Phases and their exit criteria: `docs/vision.md`. Current state and next step: `docs/STATE.md`.

## Plans

The status word is copied from the first line of each plan's `requirements.md` (checked by
`scripts/check.py`).

| Plan | Title | Phase | Status |
|---|---|---|---|
| 001 | [MVP: shared project files, builds and runs](../plans/001-mvp-context-exchange/requirements.md) | 1 | In progress |
| 002 | [Remote object storage (R2 first, S3-compatible) with local fallback](../plans/002-object-storage/requirements.md) | 1 | In progress |
| 003 | [Users, project invitations and agent sign-in](../plans/003-users-and-agent-sign-in/requirements.md) | 1 | Waiting for approval |

## Backlog

Items not yet in a plan, by phase. A plan takes items from here.

### Phase 1: MVP, shared project files, builds and runs
- [x] Plan 001: MVP (mockup round 4d, requirements, tech design, tasks).
- [ ] Retention job and blob garbage collection.
- [ ] OAuth connector (ADR 0006).
- [ ] Resumable uploads; rename of folders and files; realtime web updates.
- [ ] Mockup parts without server data yet: bound folders and storage on Projects, build "pulled by", lineage range
  switch, "N not pulled" counter, translated readiness labels (contract additions, owner decides).
- [ ] CLI checks `min_plugin_version`; code-split the web bundle.

### Phase 2: Team
- [ ] Users, roles, invitations, per-workspace access, audit log, admin screens.

### Phase 3: External clients
- [ ] Scoped API keys for apps, webhooks, summaries for cad-app.

### Phase 4: Knowledge
- [ ] Index harness knowledge from git repositories; search across projects.

### Phase 5: Harness registry
- [ ] Harness templates catalog; fork into a new project.

### Harness
- [ ] After a few weeks of use: review which skills, rules and hooks were used and trim the rest.
