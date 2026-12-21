---
packet: 0
kind: note
title: Ideas only, MCP vs plugin vs CLI, and using dev-hub with the fanatec-harness
project: dev-hub
thread: ideas-harness-integration
author: agent @ dev-pc
created: 2026-12-21T12:00+07:00
date: 2026-12-21 12:00
refs:
  - server/app/mcp/server.py
  - server/app/mcp/tools_files.py
  - server/app/mcp/tools_runs.py
  - contracts/mcp-tools.json
  - clients/CLAUDE.md
  - clients/claude-code-plugin/skills/dev-hub/SKILL.md
  - docs/decisions/0004-project-model-context-builds-runs.md
  - docs/decisions/0006-auth-machine-tokens-owner-session-cli-transfer.md
  - docs/roadmap.md
---

## Summary
A conversation with the owner, for reference only. Owner, 2026-12-21: "tôi đang tham khảo idea thôi, chưa triển khai".
**Nothing here is approved, planned or decided.** The backlog lines that point here are ideas, not scope.
Covered: how a teammate's new machine connects, what MCP, the plugin and the CLI each are, where the MCP descriptions
live, and how dev-hub could work together with the owner's harness `fanatec-harness` (a separate repository on this PC).

## Decisions
- None. The questions at the end stay open.

## Done
- No code changed. This note and the backlog lines in `docs/roadmap.md` only.

## Evidence

### Connecting a new machine (as `README.md` "Connect a computer" says; not tried on a clean machine)
1. A project owner invites the e-mail on the web (project page, Users) and sends the link; the teammate sets a name
   and a password.
2. MCP: `claude mcp add --transport http --scope user dev-hub https://dev-hub.cloud/mcp`, then `claude mcp login dev-hub`
   (or `/mcp` → dev-hub → Authenticate), sign in, name the device, Allow.
3. Plugin: `/plugin marketplace add khnguyen0211/dev-hub`, `/plugin install dev-hub@dev-hub`, then
   `devhub login https://dev-hub.cloud`. The CLI needs **Python 3.10+** (`devhub_cli/__init__.py`); a new machine
   often has none. No environment variable is needed since ADR 0011 (ADR 0006 had `DEVHUB_URL` and `DEVHUB_TOKEN`).
4. MCP alone covers reading, search, small text notes and small runs (`push_files`: 20 files of 1 MB, text;
   `push_run`: logs up to 1 MB each). Files on disk, builds and large or binary logs need the CLI.
- Not verified: the steps on a clean machine; that Claude Code puts the plugin's `bin/devhub` on PATH; whether a
  claude.ai custom connector works with dev-hub's OAuth.

### MCP, plugin and CLI (explained to the owner)
| Concept | Layer | In dev-hub |
|---|---|---|
| MCP | Protocol: Claude calls tools of a server | 10 tools served at `/mcp` |
| REST API | Protocol for programs | Used by the CLI and the web |
| CLI `devhub` | A program on the user's machine, client of the REST API | Moves files on disk, builds, large logs; bytes never pass through the model |
| Plugin | Packaging and distribution for Claude Code | Ships the skill `SKILL.md` and the CLI; one command to install, one to update |
- Why heavy work does not go through MCP: the model would have to put the file content into tool arguments
  (context cost, base64 for binaries, request size), and a remote MCP server cannot read the user's disk (ADR 0006).
- The plugin exists because of the CLI. Without the CLI it has little reason to exist: the skill mostly repeats the
  server instructions and tool descriptions. It cannot ship the MCP address, since each team hosts its own server
  (plan 003 D10.11).
- History, checked in the ADRs: MCP by the owner (ADR 0003); the plugin with its skill proposed by the agent and
  approved by the owner (ADR 0004); the CLI decided by the agent under the owner's auto-approve for plan 001
  (ADR 0006, superseded by 0011, CLI kept).

### Where the MCP descriptions live
| Layer | File | When an agent gets it |
|---|---|---|
| Server instructions | `server/app/mcp/server.py` `INSTRUCTIONS`, passed to `MCPServer(instructions=…)` | Once per connection, in the system prompt |
| Tool descriptions (docstrings) | `server/app/mcp/tools_files.py` (6 tools), `tools_runs.py` (4 tools) | With the tool list |
| Parameter descriptions (`Field(description=…)`) | The tool signatures, `server/app/mcp/presenters.py` | In each tool's schema |
| Snapshot | `contracts/mcp-tools.json` | Never; `scripts/check.py` fails when the code and the snapshot differ |
- Gap found: `INSTRUCTIONS` ("Large files, builds and logs move with the `devhub` CLI of the plugin") and the
  docstrings of `push_files`, `read_file`, `push_run` point to `devhub` commands; an agent without the plugin is sent to
  a command it does not have. Changing them is a contract change (snapshot, scenario evals, owner).

### dev-hub with the fanatec-harness: what the data showed
The harness (`fanatec-harness`) is the analysis brain: 16 repositories read-only in `src/`, `knowledge/`, skills
`ticket-context` (brief in `tickets/<KEY>/brief.md`) and `dev-build-deploy-test` (build, deploy kit, test, fix).
dev-hub already carried one ticket's test loop between the dev PC and the test PC (plans and verdicts as files, four
runs). Customer content stays out of this public repository (`docs/context-packet.md`); only the shape is noted.
| Seen in that project's runs (2026-12-21) | Manual step it shows |
|---|---|
| Two runs: the full log (about 1 MB each) was not attached because the test PC has no CLI | Logs summarised by hand; the dev side never gets the raw log |
| No run names a build; the project has no build; hashes typed into run summaries | Test kits moved by hand; no run → build link |
| Every run lists data the tester did not record; settings from an earlier plan left on; one log overwritten | The project's test rules depend on memory |
| The newest run was never pulled | A new result nobody was told about |
| Briefs exist only in the harness git on the laptop | Nothing for a teammate's review |

### Ideas (not approved)
Roles: the harness is the brain (code and analysis); dev-hub is the courier (briefs, plans, builds, runs between
machines and people).

Loop for one ticket:
1. `ticket-context` brief → also pushed to `Tickets/<KEY>/brief.md`.
2. `dev-build-deploy-test` step 4: `devhub publish-build <version>` with `build-info.txt` as notes, instead of a zip.
3. Push `plan-NN.md` (as today).
4. Test PC: `devhub pull-build`, test, `devhub push-run --build <version>` with full logs.
5. Laptop, step 8: read the run; the run → build link replaces the hand check of the tested binary.
6. At MR time: push `review.md`.

Use case 1, cross review:
- The author pushes `brief.md` and `review.md` (each diff hunk → the brief claim it implements → the run that proves it,
  open risks).
- The reviewer's agent pulls them, reads the MR diff (GitLab MCP), and verifies claims instead of re-analysing:
  `check-citations.py` on the brief, opens the cited lines, checks every hunk has a reason.
- Against anchoring on a wrong brief: the reviewer re-derives only the conditions table (`ticket-context` steps 2
  and 6): does the root cause explain every "only when".

Use case 2, test machine:
- Plugin and Python on the test PC → full logs through `devhub push-run`.
- Builds published instead of zip kits.
- A plan template with a "Must record" section (phase times, what the tester felt and saw, counts, debug settings
  reset); the test agent asks for each before pushing.
- A collector script for the test PC: sets the plan's debug settings, stamps phase markers when the tester says so,
  copies logs as soon as the app under test quits, resets the settings, fills the environment. It should ship in the
  plugin or the harness (reviewed code), never run straight from a file stored in dev-hub (trust boundary).
- A subset of the harness knowledge for the test agent (log locations, debug settings, device list, glossary), as a
  hand-written session file did for an earlier ticket.

Three levels:
| Level | Work | dev-hub code change |
|---|---|---|
| Now | CLI on the test PC, publish builds, push briefs, plan template | No |
| Harness | dev-hub steps in `dev-build-deploy-test` (4, 6, 8) and at the end of `ticket-context`; skill `review-from-brief`; a SessionStart hook that lists unread runs | No (in `fanatec-harness`) |
| dev-hub | (a) an inbox for agents: runs and plans this user has not pulled; (b) a ticket key field on runs instead of a naming convention; (c) search across runs for an error signature | Yes: plan, contract, owner |
Long term, (c) with the team's briefs is a shared memory: a new ticket with a known symptom finds the earlier
ticket that explained it.

- Verified: the run facts above (MCP `list_runs` on production, 2026-12-21); the harness files named.
- Inferred: review effort falls to a small part of a fresh analysis (not measured).

## Next
1. Nothing until the owner decides. If the owner starts: the "Now" level on the next ticket, then measure the steps saved.

## Open questions
- Customer data (logs, briefs with code citations, internal builds) sits on the owner's personal VPS; does the
  customer allow it, and for the whole team?
- The Akamai trial ends about 2027-02-25: where dev-hub runs if the team depends on it.
- Teammates have no harness yet (harness roadmap Phase 4, a plugin): harness first, or review from briefs only?
- The collector script lives in the plugin or the harness, not in dev-hub storage: agreed?
- Make `INSTRUCTIONS` and the docstrings conditional on the CLI being installed (contract change)?
- Replace the CLI later by "MCP returns a short-lived upload link + `curl`" (fewer installs, still a shell step)?
- Is the rename of folders worth a feature (the production fix of 11:10 was SQL)?
