# Plan 009: Fix the known issues and technical debt, with a safety net — Tasks

## 0. Conventions and stop points

**How to work on a task.** Read its row, the design section it names, and the `CLAUDE.md` of the folder. Then:
1. `git branch --show-current` says `develop`. Never commit on `main`.
2. Write the tests of the row. Run them: they fail for the reason the issue names. Keep that output for the evidence.
   A test that passes at once means the issue is not there: stop the task, write it in §3, go on with the next one.
3. Write the code of the design section. Nothing else goes into the diff.
4. In the same commit: the docs the change makes wrong (`docs/architecture.md`, `docs/glossary.md`, `docs/security.md`, the
   folder's `CLAUDE.md`). T34 is only for what was wrong before this plan.
5. Run the check of the row, then `python scripts/check.py`. A web task also runs the UI checks (D9.3) and the agent
   looks at the pictures.
6. Fill in Evidence (command, result, commit) and tick the row.

A group ends with `python scripts/check.py --full` green, `/checkpoint` and one commit with explicit paths. Messages:
`fix(server): …`, `fix(plugin): …`, `fix(web): …`, `feat(harness): …` for `scripts/` and `.claude/`. G1 (migration, access),
G3 (uploads) and G5 (contracts) get the `reviewer` before they close, on the diff since the last release. The next session continues at the first row without a tick.

| Group | Tasks | Ends with |
|---|---|---|
| G0 Safety net | T1–T6 | Commit |
| G1 Records and trust | T7–T10 | Commit, then **release 1** (T11) |
| G2 Text and logs | T12–T16 | Commit |
| G3 CLI | T17–T21 | Commit, then **release 2** (T22) |
| G4 Speed | T23–T25 | Commit |
| G5 Contracts and MCP | T26–T28 | Commit |
| G6 Web | T29–T33 | Commit |
| G7 Docs | T34 | Commit, then **release 3** (T35), owner check (T36) |

Commands used below (from the repository root in Git Bash; on this PC port 8080 is taken):

| Name | Command |
|---|---|
| test database | `docker compose -f deploy/compose.test.yaml up -d --wait` |
| unit | `cd server && uv run pytest -q tests/unit/<file>` |
| integration | `cd server && uv run pytest -q tests/integration/<file>` |
| plugin | `cd clients/claude-code-plugin && python -m unittest discover -s tests -p "test_*.py"` |
| contracts | `cd server && uv run python -m app.contracts write`, then `cd web && npm run gen:api` |
| e2e | `DEVHUB_HTTP_PORT=8090 python scripts/e2e.py` (leaves the stack running), with `--down` for a release |
| ui | `cd web && DEVHUB_E2E_URL=http://localhost:8090 npm run e2e:ui` |
| ui pictures | The same with `DEVHUB_UI_BASELINE=1`; `-- --update-snapshots` writes new ones |
| rehearsal | `python scripts/upgrade_rehearsal.py --from <commit>` |

**Stop and ask the owner:**
- The plan is not `Approved`; or a decision of requirements §9 was answered differently and the design does not say how.
- Every push is the owner's. The owner is away (2026-12-23), so the agent merges a tested release into `main`, goes back to
  `develop` and continues; §2 says how the owner pushes the three.
- Anything on the VPS, reading too, without the owner's approval in the prompt.
- D8.4 (the owner, before the first push) shows more than 50 MB of text, or a description written by a member.
- A golden answer or an existing test must change and neither D4 nor the table of D9.1 names it.
- A contract change that D4 does not list. A new runtime dependency.
- T5 finds more than 15 layout defects.
- `git merge --ff-only` refuses. A deploy or the smoke test is red: read D8.3 first, then report which row applies.
- The same check fails three times with different fixes: report what was tried.

**Never:** weaken a test, raise a timeout or a limit to get green, use `--no-verify`, delete a volume that is not named
`devhub-e2e`, `devhub-rehearsal` or `devhub-test`, or put customer data in a test, a fixture or a picture.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | **Start.** Status `In progress` in `requirements.md` and the roadmap. Write the ADRs with the owner's answers of §9: 0025 run numbers are never reused (ADR 0020 gets "one line superseded by 0025"); 0026 owners write folder descriptions; 0027 what is text and what is an error line. Index them | `docs/decisions/0025-run-numbers-are-never-reused.md`, `docs/decisions/0026-only-owners-write-folder-descriptions.md`, `docs/decisions/0027-ansi-text-and-one-rule-for-error-lines.md`, `docs/decisions/0020-move-files-and-delete-builds-and-runs-from-the-web.md`, `docs/decisions/README.md`, `docs/roadmap.md` | D10 | `python scripts/check.py` | [x] | 2026-12-23: ADR 0025, 0026, 0027 written and indexed; `check.py` GREEN |
| T2 | **Checks side by side.** Measure `python scripts/check.py` once before. `run_lanes(steps: list[tuple[str, Callable[[], list[str]]]], jobs: int) -> int` (failed steps). `--jobs`, default 3. A step that raises is a FAIL with its message, never a lost step. Tests: order of output, a failing step, a raising step, `--jobs 1` | `scripts/checks/lanes.py`, `scripts/check.py`, `scripts/checks/tests/test_lanes.py`, `scripts/checks/integration_shards.py` | D9.5 | Five runs in a row GREEN; time at most 60 % of the first measurement. Red once: find the cause, `--jobs 2` as default when it is load | [x] | 2026-12-23: `check.py` 185 s → 51 s (28 %), 7 runs GREEN; integration tests 575 s → 142 s in 8 shards, the same 271 tests passed (§3 T2) |
| T3 | **Golden answers.** One fixed project through the API with a fixed clock where the app has one; write the 14 answers from today's code | `server/tests/integration/test_golden_answers.py`, `server/tests/integration/golden_support.py`, `server/tests/integration/golden/*.json` | D9.2 | integration `test_golden_answers.py` twice green; changing one field name by hand makes it red | [x] | 2026-12-23: 14 files written from the code of `13f6b32`; green twice; a renamed field makes it red |
| T4 | **Rehearsal.** All nine steps, with a summary table. Test the test: with `--from 13f6b32` on unchanged code it is GREEN; with one answer field renamed by hand it is RED at step 5 | `scripts/upgrade_rehearsal.py`, `scripts/rehearsal_support/__init__.py`, `scripts/rehearsal_support/old_stack.py`, `scripts/rehearsal_support/answers.py`, `scripts/e2e_support/clients.py` | D9.4 | rehearsal `13f6b32`; `docker ps -a` and `docker volume ls` show nothing named `devhub-rehearsal` after it | [x] | 2026-12-23: `--from 13f6b32` on unchanged code: steps 1–5 PASS, step 6 FAIL "run #4 was deleted, the next one is #4, not #5", which is I2. Nothing named `devhub-rehearsal` left. Steps 7–9 run after T8 (§3 T4) |
| T5 | **Layout check.** Fixtures, the page table, the seven rules, `KNOWN_DEFECTS`, the pixel spec. Each rule has a test page of its own (`page.setContent`) that breaks exactly that rule, so a rule that finds nothing is noticed. Write the first pictures and look at all of them: a fault the rules do not see goes into §3 as a defect too | `web/playwright.ui.config.ts`, `web/playwright.config.ts`, `web/package.json`, `web/e2e/support/ui-fixtures.ts`, `web/e2e/support/ui-pages.ts`, `web/e2e/support/mock-api.ts`, `web/e2e/support/layout-checks.ts`, `web/e2e/support/known-defects.ts`, `web/e2e/ui/layout-checks.spec.ts`, `web/e2e/ui/ui-layout.spec.ts`, `web/e2e/ui/ui-pixels.spec.ts` | D9.3 | ui; ui pictures twice in a row without a difference; `npm run typecheck` | [x] | 2026-12-23: 117 layout tests (9 of them test the rules), 108 pictures equal in the second run, all looked at; 12 root causes in `known-defects.ts` (§3 T5) |
| T6 | **UI check in e2e and CI.** `browser_walk` runs `npm run e2e:ui` after the walks. CI needs no new step, since it runs `e2e.py`; its comments name the UI check. Close G0 | `scripts/e2e.py`, `.github/workflows/check.yml`, `web/CLAUDE.md` | D9.3 | e2e `--down`; the `e2e` job stays under 30 minutes at the next push | [x] | 2026-12-23: `e2e.py --down` GREEN with S1–S19 and the UI check (83 s) |
| T7 | **Migration 0006 and the search vector (I1).** Tests: `test_a_text_with_many_words_is_stored_and_found` (58,000 MD5 words: 201, and a search finds the first word); in `test_migration_0006.py`: data at 0005 with runs 1 to 3 and a deleted run 4 in the activity → counter 4; a project without runs → 0; the GIN index exists; downgrade then upgrade again keeps rows and the counter; a row with the big text survives the downgrade | `server/migrations/versions/0006_run_counter_and_search_vector.py`, `server/app/modules/files/models.py`, `server/app/modules/projects/models.py`, `server/tests/integration/test_migration_0006.py`, `server/tests/integration/test_files.py`, `server/Dockerfile` | D3.1, D3.2, D3.3, D8 | integration `test_migration_0006.py`, `test_migration_0005.py`, `test_files.py` | [x] | 2026-12-23: before the fix the push of 58,000 words answered 500 `internal`; after it `test_migration_0006.py` and `test_files.py` pass, the counter fills 4 / 2 / 0, downgrade and second upgrade keep every row |
| T8 | **Run numbers (I2).** Tests: `test_run_numbers_are_never_reused` (push, delete, push → 2; delete an older one; two pushes at once get two numbers; a refused push and a repeated `client_key` take none; a counter behind `max(number)` catches up). Fix the docstring of `RunsService.delete` | `server/app/modules/projects/service.py`, `server/app/modules/runs/service.py`, `server/tests/integration/test_run_numbers.py`, `server/tests/integration/test_move_and_delete_records.py` | D5.1 | integration both files | [x] | 2026-12-23: before, `test_run_numbers_are_never_reused` and `test_a_counter_behind_the_newest_run_catches_up` failed; after, 4 passed |
| T9 | **Pulled by another device (I5).** `_record_pull` returns when `actor.device_id is None or actor.device_id == run.device_id`. Tests: same user, other device → listed, and gone from `not_pulled`; the pushing device → not listed; the web → not listed; another user → listed as today. Glossary and architecture say "other devices" | `server/app/modules/runs/service.py`, `server/app/modules/runs/presenting.py`, `server/tests/integration/test_builds_runs.py`, `docs/glossary.md`, `docs/architecture.md` | D5.1 | integration `test_builds_runs.py` | [x] | 2026-12-23: before, `test_a_pull_by_another_device_of_the_same_user_counts` failed; after, passed |
| T10 | **Folder descriptions (I4).** First show that a member can do it today. Then refuse. Tests: member with a description → 403 with the code and fix, nothing created, activity entry; only spaces → created; member without → created; owner → created; setting off → today's refusal first. e2e S20 and S24 (`s20_records_keep_their_identity`, `s24_folder_descriptions`). Close G1 | `server/app/modules/projects/folders_service.py`, `server/app/modules/projects/problems.py`, `server/tests/integration/test_folders_explicit.py`, `scripts/e2e_support/scenarios.py`, `scripts/e2e_support/scenarios_plan009.py`, `scripts/e2e.py`, `docs/security.md` | D4.1, D6 | integration `test_folders_explicit.py`; e2e; `python scripts/check.py --full` | [x] | 2026-12-23: before, a member's description was stored (201); after, 403 `description_needs_owner`. e2e S20 and S24 PASS; rehearsal from `13f6b32` GREEN, 9 steps |
| T11 | **Release 1 (server 0.3.1).** D8.2 steps 1 to 6 from `13f6b32`. D8.4, the push and steps 7 and 8 are the owner's (§2). Owner's check on production: push a run, delete it, push again: the number goes on; search finds a known word | `server/app/config.py`, `server/pyproject.toml`, `server/uv.lock`, `web/package.json`, `web/package-lock.json`, `docs/STATE.md` | D8 | Steps 1 to 6 of D8.2 with their results | [x] | 2026-12-23: 0.3.1. D8.2: `check.py --full` GREEN; `e2e.py --down` GREEN; rehearsal from `13f6b32` GREEN; `reviewer` findings fixed (§3 G1 review); merged into `main` locally. Open, the owner's: D8.4, the push, steps 7 and 8 |
| T12 | **One rule for lines (I9).** Tests: form feed, U+2028, `\r`, `\r\n`, no end, empty; every line of such a file is reached by following `next_from_line`, over REST and MCP; a row with a wrong stored `line_count` still gives the right total. Add `check_line_split` with its test | `server/app/shared/text.py`, `server/app/modules/files/reads.py`, `server/app/mcp/presenters.py`, `server/tests/unit/test_text_lines.py`, `server/tests/integration/test_files.py`, `scripts/checks/single_place_checks.py`, `scripts/checks/tests/test_single_place_checks.py` | D5.4, D2 | unit, integration, `python scripts/check.py` | [x] | 2026-12-23: before, a text with a form feed, U+2028 and `\r` lost lines; after, all 20 cases of `test_text_lines.py` and the paging test pass, also with a wrong stored count |
| T13 | **Error lines (I6).** The examples file, both rules, both suites. Hostile lines of 2 MB (one long word; `" 0"` repeated; `"error"` with spaces) each under 1 s. `CodeView` uses `isErrorLine`. Add `check_error_rule` with its test. The old runs keep their counts (D10.8): the runs page may mark more lines than it counts for them | `server/app/shared/error_lines.py`, `server/app/shared/text.py`, `server/app/infra/text_files.py`, `server/tests/fixtures/error_lines.json`, `server/tests/unit/test_error_lines.py`, `web/src/lib/error-line.ts`, `web/src/lib/error-line.test.ts`, `web/src/components/ui/CodeView.tsx`, `scripts/checks/single_place_checks.py`, `scripts/checks/tests/test_single_place_checks.py` | D5.5, D2 | unit, `cd web && npm test`, ui pictures | [x] | 2026-12-23: 17 + 12 examples right on the server and on the web; lines of 2 MB under 1 s; 108 pictures: no difference from the new rule |
| T14 | **Encodings (I7).** Tests: German text in cp1252; UTF-16 LE and BE without BOM; a run with such a log is readable, counted and filtered; an odd number of bytes; PNG, zip, exe head and random bytes stay binary; the two changed tests of D9.1 | `server/app/shared/content_kind.py`, `server/tests/unit/test_content_kind.py`, `server/tests/integration/test_record_files.py` | D5.6 | unit, integration | [x] | 2026-12-23: before, 7 unit tests and the run with UTF-16 and ANSI logs failed; after, pass. 1 of 9,196 Windows binaries is taken for text (§3 T14) |
| T15 | **Search lines (I8).** Tests: a phrase; two words, best lines first; `-word`; `or`; `ack` in `ack_ms`; Vietnamese words; a part of a word falls back to today's rule. The golden `/search` changes: explain each changed line in the evidence | `server/app/modules/files/search_lines.py`, `server/app/modules/files/reads.py`, `server/tests/unit/test_search_lines.py`, `server/tests/integration/golden/search.json`, `scripts/checks/single_place_checks.py` | D5.7 | unit, integration `test_files.py`, `test_golden_answers.py` | [x] | 2026-12-23: before, `ack` answered `package`; after, 13 unit tests and the integration test pass. The golden `/search` did not change: its lines hold the most terms in both rules, so `ALLOWED_CHANGES` stays empty |
| T16 | **Database log line (I17).** `extra={"fields": {"sqlstate": …, "constraint": …, "handled": …}}`. Test: the JSON of a unique conflict holds all three and no value of the row. Add `check_log_extra` with its test. Close G2 | `server/app/infra/db.py`, `server/tests/unit/test_db_conflicts.py`, `scripts/checks/single_place_checks.py`, `scripts/checks/tests/test_single_place_checks.py` | D2 | unit; `python scripts/check.py --full` | [x] | 2026-12-23: before, the JSON line had no `sqlstate`; after, all three fields and no value of the row. `check.py --full` GREEN |
| T17 | **Push leaves out removed files (I3).** Move `plan_local` first, without a change, tests green. Then the table of D5.2, `--restore`, `status`. Tests: deleted on the server; moved; never synced → add; synced and changed here; only removed files → exit 0; `--restore`; a state of another project; a state without `project`; `init` after the project was deleted | `clients/claude-code-plugin/devhub_cli/push_plan.py`, `clients/claude-code-plugin/devhub_cli/commands_files.py`, `clients/claude-code-plugin/devhub_cli/config.py`, `clients/claude-code-plugin/devhub_cli/main.py`, `clients/claude-code-plugin/tests/test_push_plan.py`, `clients/claude-code-plugin/tests/test_listing_and_config.py` | D5.2, D4.3 | plugin | [x] | 2026-12-23: 10 tests in `test_push_plan.py`, two in `test_listing_and_config.py`; S21 with the real CLI |
| T18 | **Pull lists and prunes.** Tests: listed without `--prune`; pruned when unchanged; kept when changed; only below the asked folder; `--prune` with `--build` → exit 2; a path in the state that leaves the folder (`../x`) is refused by `safe_target` | `clients/claude-code-plugin/devhub_cli/commands_files.py`, `clients/claude-code-plugin/devhub_cli/main.py`, `clients/claude-code-plugin/tests/test_pull_prune.py` | D5.2, D4.3 | plugin | [x] | 2026-12-23: 9 tests in `test_pull_prune.py`; a rename of letter case on the server deletes nothing (§3 T18) |
| T19 | **Retries and pending keys (I10).** Tests with `fake_hub.py`: the answer is lost after storing → one run on the server; 503 with `Retry-After`; three failures → the error, and the next command sends the same key; a success, then the same command → another key; a refusal sent early is shown; `post` is sent once; a damaged file; waits are injected, never slept | `clients/claude-code-plugin/devhub_cli/http.py`, `clients/claude-code-plugin/devhub_cli/pending_keys.py`, `clients/claude-code-plugin/devhub_cli/commands_builds_runs.py`, `clients/claude-code-plugin/tests/fake_hub.py`, `clients/claude-code-plugin/tests/test_http_client.py`, `clients/claude-code-plugin/tests/test_pending_keys.py` | D5.3, D7 | plugin | [x] | 2026-12-23: 8 tests of lost connections and 6 of pending keys, repeated four times without a failure; no test waits |
| T20 | **Secret names and existing versions (I11, I12).** Tests: `credentials.txt` and `.env` refused with a missing file in one list; allowed by name; a version with equal files → exit 0; with other files → exit 1 and no upload request; 404 → upload; 403 passes through | `clients/claude-code-plugin/devhub_cli/record_files.py`, `clients/claude-code-plugin/devhub_cli/build_exists.py`, `clients/claude-code-plugin/devhub_cli/commands_builds_runs.py`, `clients/claude-code-plugin/devhub_cli/main.py`, `clients/claude-code-plugin/tests/test_record_files.py`, `clients/claude-code-plugin/tests/test_build_exists.py` | D5.3, D4.3 | plugin | [x] | 2026-12-23: 2 tests in `test_record_files.py`, 4 in `test_build_exists.py`; S21 |
| T21 | **Plugin 0.4.0 and S21.** The skill says: removed files, `--prune`, never `--allow-secret-name` without the user's word, repeat the same command after a lost connection, descriptions only by owners. Changelog. e2e `s21_the_cli_is_safe_to_repeat`. Close G3 | `clients/claude-code-plugin/.claude-plugin/plugin.json`, `clients/claude-code-plugin/devhub_cli/__init__.py`, `clients/claude-code-plugin/CHANGELOG.md`, `clients/claude-code-plugin/skills/dev-hub/SKILL.md`, `clients/CLAUDE.md`, `scripts/e2e_support/scenarios_plan009.py`, `scripts/e2e.py` | D4.3, D8.1 | plugin; e2e; `python scripts/check.py --full` | [x] | 2026-12-23: plugin 0.4.0, `claude plugin validate` passed, 109 plugin tests; `e2e.py --down` GREEN with S21 |
| T22 | **Release 2 (server 0.3.2, plugin 0.4.0).** D8.2. Owner's check: update the plugin on one PC, `devhub status`, `devhub push --dry-run` in a bound folder; push a small run from the other PC, still on the old plugin | `server/app/config.py`, `server/pyproject.toml`, `server/uv.lock`, `web/package.json`, `web/package-lock.json`, `docs/STATE.md` | D8 | As T11 | [ ] | |
| T23 | **Lists without texts (I13).** `test_statement_counts.py` first (tree). Deferred columns, `undefer` in the four places, `_as_of` with three columns. Reading, searching and moving a file still have their text | `server/app/modules/files/models.py`, `server/app/modules/files/repository.py`, `server/app/modules/files/reads.py`, `server/app/modules/files/moving.py`, `server/tests/integration/statement_support.py`, `server/tests/integration/test_statement_counts.py` | D3.4, D9.2 | integration: `test_statement_counts.py`, `test_files.py`, `test_move_and_delete_records.py`, `test_golden_answers.py` unchanged | [ ] | |
| T24 | **Builds and runs in batches (I14).** The batch reads, `list_rows` with ids, `out_many` | `server/app/modules/builds/repository.py`, `server/app/modules/builds/service.py`, `server/app/modules/runs/repository.py`, `server/app/modules/runs/service.py`, `server/app/modules/runs/presenting.py`, `server/tests/integration/test_statement_counts.py` | D5.8 | The same number of statements for 3 and 30 rows; golden unchanged | [ ] | |
| T25 | **Overview and `get_project` (I14).** `count`, `project_summary`, 20 builds. Test: 205 builds → `build_count` 205 in the overview, the projects list and MCP. Close G4 | `server/app/modules/overview/service.py`, `server/app/modules/builds/service.py`, `server/app/mcp/tools_files.py`, `server/tests/integration/test_overview_counts.py`, `server/tests/integration/test_statement_counts.py` | D5.8 | integration; golden unchanged; `python scripts/check.py --full` | [ ] | |
| T26 | **`before` for builds and revisions.** Tests: two builds with the same time are neither lost nor doubled; unknown version → 404; `before` with `cursor` → 422; the last page; a build of another project → 404. Regenerate the contracts, read the diff: only two query parameters | `server/app/api/routes/builds_runs.py`, `server/app/api/routes/files.py`, `server/app/modules/overview/service.py`, `server/app/modules/builds/service.py`, `server/app/modules/builds/repository.py`, `server/app/modules/files/reads.py`, `server/tests/integration/test_paging.py`, `contracts/openapi.json`, `web/src/api/api-types.ts` | D4.1 | integration; contracts check | [ ] | |
| T27 | **MCP (I15).** Skill `mcp-tool-design`. Tests: `detail` default equals today's answer field for field, plus `file_count`; brief; `run` and its unknown number, and that it marks nothing pulled; `list_builds` with an old version, `before`, both; 30 runs of 10 files in brief under 20,000 characters. The plugin's skill names the new arguments. e2e S23 `s23_find_a_run_over_mcp` | `server/app/mcp/tools_runs.py`, `server/app/mcp/presenters.py`, `server/app/mcp/server.py`, `server/tests/integration/test_mcp.py`, `contracts/mcp-tools.json`, `clients/claude-code-plugin/skills/dev-hub/SKILL.md`, `clients/claude-code-plugin/CHANGELOG.md`, `clients/claude-code-plugin/.claude-plugin/plugin.json`, `clients/claude-code-plugin/devhub_cli/__init__.py`, `server/CLAUDE.md`, `scripts/e2e_support/scenarios_plan009.py` | D4.2 | integration `test_mcp.py`; the snapshot diff holds only what D4.2 lists; plugin 0.4.1 | [ ] | |
| T28 | **Evals.** `/scenario-eval` on the new scenario and both existing ones, on the local stack. A failed scenario: change the description, not the scenario, and run again; after two changes report. Close G5 | `evals/scenarios/find-the-failed-run-among-many.md` | D9.6 | Three passes, transcripts in `test-output/evals/`; `python scripts/check.py --full` | [ ] | |
| T29 | **LoadMore.** `LoadMore({ hasMore, pending, error, onLoad, label })`: nothing when `hasMore` is false; disabled with "Loading…" / "Đang tải…" while pending; `ErrorText` above the button on an error. Story with the three states; unit test with keyboard | `web/src/components/ui/LoadMore.tsx`, `web/src/components/ui/LoadMore.stories.tsx`, `web/src/components/ui/load-more.test.tsx`, `docs/design-system.md` | D5.9 | `npm test`, `npm run build-storybook` | [ ] | |
| T30 | **Runs, builds, activity (I16).** The hooks return the flat rows and `hasMore`; every place that reads them is changed. Tests with a fake API: two pages without doubles, a filter resets, a deleted row disappears, the 30 s refresh only with one page. Count `100+`. The comment in `app.tsx` says what is so | `web/src/api/use-builds-runs.ts`, `web/src/api/use-builds-runs.test.tsx`, `web/src/features/runs/runs-page.tsx`, `web/src/features/runs/runs-explorer.tsx`, `web/src/features/builds/builds-page.tsx`, `web/src/features/builds/build-detail.tsx`, `web/src/features/activity/activity-page.tsx`, `web/src/app.tsx` | D5.9 | `npm test`; ui; ui pictures: only the pages with a next page differ | [ ] | |
| T31 | **Files and revisions (I16).** All pages with the limits, the notes | `web/src/api/use-files.ts`, `web/src/api/use-files.test.tsx`, `web/src/features/files/files-page.tsx` | D5.9 | `npm test`; ui; ui pictures | [ ] | |
| T32 | **S22 in the real browser.** `e2e.py` adds a project `paging-project` with 130 runs, 130 builds and 1,100 small files, over the API. The spec loads all of them, opens the oldest run and file, console clean | `scripts/e2e_support/scenarios_plan009.py`, `scripts/e2e.py`, `web/e2e/s22-paging.spec.ts` | D5.9, D9.3 | e2e | [ ] | |
| T33 | **Layout defects (I20).** Fix each entry of `KNOWN_DEFECTS` and each one of §3 in the shared style first, in a page only when it is that page's own; remove the entry with its fix. Look at every page at the four sizes in light and dark, and once on the running app with real e2e data. Close G6 | `web/src/styles/app.css`, `web/src/styles/shell.css`, `web/src/styles/components-core.css`, `web/src/styles/components-layout.css`, `web/e2e/ui/ui-layout.spec.ts` | D9.3 | ui with an empty `KNOWN_DEFECTS`; ui pictures; screenshots named in the evidence; `python scripts/check.py --full` | [ ] | |
| T34 | **Documents (I18).** `docs/security.md`: retention and size per workspace are not there yet, and what is; the CLI's secret rule. `CLAUDE.md`, `deploy/CLAUDE.md`, `.github/workflows/check.yml`, the head of `scripts/e2e.py`: scenarios S1–S24. `docs/architecture.md`: counter, search function, new arguments, paging. Runbook: D8.3 row 2. Backlog: tick what is done, add §4. `docs/harness.md`: the UI check, the rehearsal, `--jobs`. Close G7 | `docs/security.md`, `CLAUDE.md`, `deploy/CLAUDE.md`, `.github/workflows/check.yml`, `scripts/e2e.py`, `docs/architecture.md`, `docs/roadmap.md`, `docs/harness.md` | D6, D8 | `python scripts/check.py`; each changed sentence checked against the code | [ ] | |
| T35 | **Release 3 (server 0.4.0).** D8.2. Owner's check: runs, builds, activity and files on a PC and on a phone; an agent answers "which run failed last?" | `server/app/config.py`, `server/pyproject.toml`, `server/uv.lock`, `web/package.json`, `web/package-lock.json`, `docs/STATE.md` | D8 | As T11 | [ ] | |
| T36 | **Owner check.** Status `Waiting for owner check`; after one working day (AC-10) `Done` | `docs/roadmap.md`, `docs/STATE.md` | D8 | AC-1 to AC-10 with their evidence | [ ] | |

## 2. Verification

| Level | When | What must be green |
|---|---|---|
| Task | Every task | Its check, `python scripts/check.py` |
| Group | T6, T10, T16, T21, T25, T28, T33, T34 | `python scripts/check.py --full` |
| UI | T5, T13, T29 to T33, every release | Layout check, pictures compared and looked at, console clean |
| Release | T11, T22, T35 | D8.2: full checks, e2e with S1–S24 as far as built, rehearsal there and back, reviewer, CI, deploy, smoke |
| Agent | T28 | Three scenario evals |

**Pushing the three releases (owner).** One at a time, since the first one changes the database schema and is the only one
that `update.sh` cannot undo by itself:

1. Run D8.4 on the VPS and look at both answers.
2. `git push origin <commit of T11>:main`, wait for `check` and `deploy` to be green, do the owner's check of T11.
3. The same with the commit of T22, then `git push origin develop main` for the last one.

The agent watches the runs and runs `smoke_prod.py` when the owner asks.

Issue to test, so no fix is without one:

| Issue | Task | Issue | Task | Issue | Task | Issue | Task |
|---|---|---|---|---|---|---|---|
| I1 | T7 | I6 | T13 | I11 | T20 | I16 | T30, T31, T32 |
| I2 | T8 | I7 | T14 | I12 | T20 | I17 | T16 |
| I3 | T17, T18 | I8 | T15 | I13 | T23 | I18 | T34 |
| I4 | T10 | I9 | T12 | I14 | T24, T25 | I19 | T2 |
| I5 | T9 | I10 | T19 | I15 | T27, T28 | I20 | T5, T33 |

## 3. Decided during implementation

**The plan against the harness** (owner, 2026-12-23: compare, keep the better one, update the other). Decided by: agent.

| # | Conflict | Kept | Changed |
|---|---|---|---|
| P1 | The plan added a tool `get_run`; `.claude/rules/mcp-tools.md` prefers an optional argument | Harness | `list_runs(run=…)` (D4.2, D10.14) |
| P2 | `list_builds` has no way past its limit; the rule asks for a cursor on every list | Harness | `before` on MCP too (D4.2) |
| P3 | The plan left documents to T34; the Definition of Done wants them in the commit of the change | Harness | §0 step 4 |
| P4 | Review once per release; `docs/security.md` wants it before the step closes | Harness | G1, G3 and G5 are reviewed before they close |
| P5 | Commit types for `scripts/` | Harness | `feat(harness)` |
| P6 | The journal entry had a guessed time; `/checkpoint` forbids that | Harness | The entry renamed |
| P7 | `docs/workflow.md` §6 says deploy is by hand and CD comes later; it runs since ADR 0017 | Plan | `docs/workflow.md` §6 |
| P8 | `docs/workflow.md` §4 knows no layout check and no upgrade rehearsal | Plan | `docs/workflow.md` §4, `.claude/rules/web.md` (T6, T34) |
| P9 | Nothing in the skill `/plan` compares a plan with the harness; the owner had to ask | Plan | A step in its self-review |
| P10 | `docs/conventions.md` says kebab-case for every web file; the shared components are PascalCase files | The code | `docs/conventions.md` |
| P11 | The plan stopped at each push and waited; the owner is away and wants the whole result | Owner | Three release commits, pushed one at a time (§2) |
**During the work.** Decided by: agent.

| Task | Decision or finding |
|---|---|
| (T2) | Lanes alone saved 8 %. Measured per step: ESLint and `tsc` took 102 s, the size check walked `node_modules` for 25 s, the integration tests took 575 s. So also: caches of ESLint (by content) and `tsc` in `web/node_modules/.cache`, a walk that never enters skipped folders, and the integration tests in shards with a database each (`scripts/checks/integration_shards.py`, which takes "parallel integration databases" off the list for later). The same tests run; CI starts without caches |
| (T4) | The way back is compared with answers taken right before it, so what the new code wrote is checked too. Without I2 fixed the rehearsal cannot be GREEN: the row of T4 asked for the impossible |
| (T5) | Two rules more than the design, because the pictures showed what five rules missed: `clipped` (hidden behind the edge of a box nobody can scroll) and `overlap` (a text that ends under its neighbour). With normal data at 1280 px the Download button and the time of a build lie under the Details pane, and on a phone two filters of Activity cannot be reached. Known defects are keyed by page and state, at any width, in `web/e2e/support/known-defects.ts`. Pictures: English in light, Vietnamese in dark, not all four pairs |
| G1 review | Findings of `reviewer` on the release 1 diff, all fixed: the way back must stop the server first (a restarting server migrates forward again), and the runbook has it now, not in T34; the layout check now asserts title, path and a visible error, since an unknown route ends on the overview; `run_lanes` waited forever on `SystemExit`; shards look into subfolders; ADR 0026 said the MCP instructions had changed already. Accepted: a PC connected again after a revoke is another device (glossary) |
| (T10) | The description cases are in `test_folders_explicit.py`; the role × setting × way matrix of `test_folder_structure.py` is unchanged, since a push never carries a description |
| (T11) | `compose.yaml` belongs to the version files too (`version_checks.py`) |
| (T14) | The designed rule for UTF-16 called a German log binary: the dash U+2013 ends in 0x13. Only a byte next to a zero counts as a control byte now; measured again on 9,196 binaries |
| (T15) | Punctuation at the ends of a term is dropped (`ack,` asks for `ack`), as PostgreSQL does |
| (T5) | The page behind the folder dialog scrolled by the test's own click, so its picture changed from run to run; it is set to the top now |
| (T17) | `summary` of `plan_local` gains `removed`, so `test_plan_marks_add_update_unchanged_and_stale` names it (an added key, D4.3). A test of 0.3.0 pushed twice from one folder and would have passed without looking at its second answer; each push starts clean now |
| (T18) | Names are compared by `name_key`: when only the letter case changed on the server, `--prune` on Windows would have deleted the file it had just synced |
| (T19) | Found by the tests: `read(size)` answers a download cut short like a whole one, so without a SHA-256 it was kept; an upload that broke off kept its file open, so Windows could not delete it. Both fixed |
| (T22) | Review of release 2 (`9c35182..dd7a23f`): 2 blockers, 8 to fix before the release, 3 small ones; all 13 fixed, each with a test that failed before. **D5.2 changed**: the state file is no proof that a file left the server, so `left_server` asks `GET /files/versions` for each candidate; without that a state of another project let `--prune` delete the whole folder (shown by the review) |
| (T22) | **D5.5 changed**: `0 ERROR` counted as none also in `Axis 0 ERROR: stalled`, so real errors were lost. Now only when nothing or another counter follows; 20 examples added to the shared list; two lines of 2 MB more in the time test, limit 0.1 s |
| (T22) | **D5.3 changed**: one key file per upload in `pending/` instead of `pending.json` (two commands at once lost keys). A refusal before the end of an upload is asked for again without the body: on Windows the broken connection swallows it. **D5.7**: the search picks lines in a thread, tests a plain word first and looks at 16 terms at most (73 terms on 2 MB took 10.9 s and stopped every other request) |
| (T22) | The plugin suite ran on Python 3.10 and 3.13 on Windows and 3.10 on Linux; CI has a step for 3.10 now |
| (T22) | Second review (`dd7a23f..d44bdba`): 9 of 13 fixes right, 4 in part, 6 new findings; all fixed, each with a test. `Axis 0 ERROR` alone and `Axis 0 ERROR, 3 retries` were still lost: what stands before the 0 decides now. **D5.2 changed**: `pull` replaces a synced file only when the server's history holds its content (one more request per replaced file); a name in use keeps its spelling and the pull goes on; `push` uses the server's spelling; that a file left the server is remembered in the state (`gone`), so 300 removed files are not 300 requests each time, but `--prune` always asks |
| (T22) | A small request that is reset is no longer asked again without its body: a token renewal then said "sign in again" |
| (T22) | Third review (`d44bdba..69ee1f3`): no blocker, nothing that loses a local file. Fixed: a name taken over kept the version number of the old one, so a push could replace a newer text without `stale`; a file deleted under the new spelling came back under the old one; `port 1/0 ERROR` was lost. Left: two keys when the key file is damaged and the same command starts twice at that moment |
| (T22) | New files that D2 does not name: `devhub_cli/command_pull.py`, `remote_tree.py`, `multipart.py`, `names.py`, split off because `commands_files.py` and `http.py` had a second responsibility |

## 4. For a later plan

- Retention and blob garbage collection: the owner sets what is kept and how long; then a plan with a dry run first.
- Password change and reset, deactivating a user, scopes of device tokens, a login limit that survives a restart.
- Search beyond the first 1,000,000 characters of a file, and reading project text over 2 MB (as run logs are read).
- Counting the errors of old runs again and reading the kind of old files again (`python -m app.cli records remeasure`).
- A text log of several hundred MB in one single line is read into memory at once: limit the length of a line.
- A scan of file contents for secrets on the server.
- Splitting the web bundle, with a way to keep old files for open tabs.
- An automatic runner for the scenario evals.
