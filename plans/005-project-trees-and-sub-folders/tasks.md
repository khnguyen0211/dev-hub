# Plan 005: Folders from a push, files of builds and runs, project-rooted trees, errors that say why and how — Tasks

## 0. Conventions and stop points

Work on `develop` (ADR 0016, owner 2026-12-19; until then the branch `plan/005-project-trees-and-sub-folders`,
merged into `develop` with everything it held). One commit per task group with `/checkpoint`, `git add` by explicit path. Check per
task: the command in the row, then `python scripts/check.py`; `python scripts/check.py --full` before a group closes.
Tests first where a rule is new (a failing test, then the code). Files stay under 300 lines.

Task groups and their commits: G1 = T1; G2 = T2–T4 (errors); G3 = T5–T6 (names, kinds, migration); G4 = T7–T8
(folders, push); G5 = T9–T10 (builds, runs, CLI); G6 = T11–T12 (web); G7 = T13–T16 and T18 (verify, docs, which code
runs). T17 is the owner's. T18 was added on 2026-12-19 after the early deploy (requirements §9.8); it is numbered
after T17 so no id changes, and runs before T16.

Stop points (ask the owner):
- Before T1 if the plan is not `Approved`. When it is, ADR 0014 becomes `Accepted` in T1.
- A contract change not listed in D4 (a field, an endpoint, a tool argument, an error code at the top level).
- A test that must be weakened (a threshold, a timeout, a looser assertion) to pass: never; report instead.
- T6: `names check` finds clashes in any data the agent cannot rename itself (production, the owner's staging).
- Before T6, the read-only precheck of production (tech design D11): the owner runs it on the VPS, or the agent over
  SSH when the owner's prompt approves it. Any row printed → stop: the clash is designed away with the owner first.

  ```sh
  docker compose -f compose.yaml -f deploy/compose.prod.yaml exec -T db psql -U devhub -d devhub -c "
  with newest as (select distinct on (project_id, path) project_id, path, sha256 from file_versions
                  order by project_id, path, version desc),
       entries as (select project_id, path, 'folder' as kind from folders where path <> ''
                   union all select project_id, path, 'file' from newest where sha256 is not null)
  select p.name, string_agg(e.path || ' (' || e.kind || ')', ' / ') as clash
  from entries e join projects p on p.id = e.project_id
  group by p.name, lower(e.path) having count(*) > 1;"
  ```

  (`lower()` is close enough to `name_key` for a precheck; `names check` uses the exact rule.) Expected: `(0 rows)`.
- T14: an eval that fails because of a contract (not a description): stop with the transcript.
- `git merge --ff-only develop` into `main`: only when the owner asks. Production (T17): the owner, or the agent
  over SSH with the owner's approval in the prompt.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Checks before code: `single_place_checks.py` with R3 (sniff literals only in `content_kind.py`), R5 (pure files import no infra, adapter, service or repository), R8 (`.casefold()` only in `names.py`), R10 (`role="tree"` only in `Tree.tsx`); each with a passing and a failing sample; registered in `code_checks.py`; `dependency_checks.py`: module `records` with no edges, `builds` and `runs` gain `records`, `SERVICE_ATTRIBUTES` gains `folders`, `records_intake`, `records_reader`; ADR 0014 status `Accepted` and its index row | `scripts/checks/single_place_checks.py`, `scripts/checks/tests/test_single_place_checks.py`, `scripts/checks/code_checks.py`, `scripts/checks/dependency_checks.py`, `scripts/checks/tests/test_dependency_checks.py`, `docs/decisions/0014-every-error-states-its-cause-and-its-fix.md`, `docs/decisions/README.md` | D2.3 | `python -m unittest discover -s scripts/checks/tests -t scripts`; `python scripts/check.py` green (the new step passes on today's code) | [x] | 2026-12-19: check tests 75 OK (8.8 s, 13 new in `test_single_place_checks.py`, 2 new edge tests); `check.py` GREEN 22 steps incl. "one place per decision (plan 005)"; ADR 0014 Accepted, index row (I1) |
| T2 | Error model: `ProblemSpec`, `Problem`, `Catalog`, catalog `COMMON`; `AppError(cause, *, fix, problems, details)`, `of()`, `message`, `to_dict()`; REST envelope for every handler of `api/errors.py` (app error, HTTP error, validation with `path` and `where`, database down, unexpected) with the texts of D4.1; `mcp/errors.py` `format_tool_error` used by `tool_errors` (app error, argument validation, unexpected); unit tests | `server/app/shared/problems.py`, `server/app/shared/errors.py`, `server/app/api/errors.py`, `server/app/mcp/errors.py`, `server/app/mcp/server.py`, `server/tests/unit/test_problem_catalogs.py`, `server/tests/unit/test_error_shape.py` | D2.2, D4.1, D4.3 | `uv run pytest tests/unit/test_problem_catalogs.py tests/unit/test_error_shape.py` (in `server/`) | [x] | 2026-12-19: `uv run pytest tests/unit` 121 passed (`test_problem_catalogs.py` finds every catalog by walking `app.modules.*.problems`; `test_error_shape.py` 11 tests); `test_error_envelope.py` 8 passed against Postgres |
| T3 | Every existing error gets a cause and a fix (D2.4): the 104 raise sites and `oauth/domain.py:41`, module by module; reasons used more than once go into the module's catalog (`projects`, `files`, `builds`/`runs` reasons wait for `records` in T9 and are written in place until then); tests that compare texts updated to the new texts; `test_error_envelope.py` for R1 at the edges | `server/app/modules/*/service.py`, `server/app/modules/*/domain.py`, `server/app/modules/projects/problems.py`, `server/app/modules/files/problems.py`, `server/app/api/{deps,uploads,downloads}.py`, `server/app/api/routes/system.py`, `server/app/shared/{paging,actor}.py`, `server/app/infra/blob_storage.py`, `server/tests/integration/test_error_envelope.py` | D2.4, D4.1 | mypy (step "server types") green: no error without a fix; `python scripts/check.py --full` green | [x] | 2026-12-19: `uv run mypy app` "no issues found in 119 source files" (every raise has a fix); catalogs `projects` (6 codes), `files` (10 codes, `listed_twice` and `invalid_sha256` new); `uv run pytest tests/integration` 182 passed (1 MCP text test updated to the new lines); `check.py` GREEN 22/22. `--full` at the G2 checkpoint |
| T4 | Clients show cause and fix: web `ApiError.cause/fix/problems`, `ErrorState` shows cause, "Fix:" and the code, forms show a field's problem; plugin `ApiError` and output (`error:`, `fix:`, problems; a 0.2.0 answer without `cause` prints `message`; `--json` carries them) | `web/src/lib/api.ts`, `web/src/components/ui/ErrorState.tsx`, `web/src/components/ui/ui-components.test.tsx`, `clients/claude-code-plugin/devhub_cli/http.py`, `clients/claude-code-plugin/devhub_cli/output.py`, `clients/claude-code-plugin/tests/test_error_output.py` | D4.4, D4.5 | `npm run test` (in `web/`); plugin unit tests (step of `check.py`) | [x] | 2026-12-19: web `ErrorText` (cause, "Fix:"/"Cách sửa:", problems, cap 20) used by `ErrorState` and the 11 form notes; `error-text.test.tsx` 7 passed; plugin `ApiError.lines()/data()`, `error:` prefix, `test_error_output.py` 8 passed (52 plugin tests OK); `claude plugin validate` passed |
| T5 | Names and content kind: `name_key`, `find_name_clashes`; `ContentKind`, `Sniffed`, `DETECTORS` (six, D5.4 order, UTF-32 before UTF-16), `sniff`, `decode`; `decode_text` and `_looks_text` removed and their callers moved (`files` push content, `runs` scan); `scan_text_file` and `read_line_slice` take the encoding; unit tests including R4 coverage | `server/app/shared/names.py`, `server/app/shared/content_kind.py`, `server/app/shared/text.py`, `server/app/infra/text_files.py`, `server/app/modules/files/service.py`, `server/app/modules/runs/service.py`, `server/tests/unit/test_names.py`, `server/tests/unit/test_content_kind.py` | D2.1, D5.4, D10.4, D10.5 | `uv run pytest tests/unit/test_names.py tests/unit/test_content_kind.py`; step "one place per decision" green | [x] | 2026-12-19: `uv run pytest tests/unit/test_names.py tests/unit/test_content_kind.py tests/unit/test_text_files.py` 33 passed (R4: detector names and order asserted); unit 154 passed; step "one place per decision" green with R3 and R8 now enforced; `decode_text` and `_looks_text` removed |
| T6 | After the production precheck of §0. Migration 0005 (D3: setting, `path_key` with the stop on clashes of spelling and of folder/file, `created_revision`, `kind`, build `line_count`); models; repositories write `path_key` from `name_key`; `python -m app.cli names check` (D5.5, `text()` queries, `find_name_clashes`); `update.sh` runs it before `start.sh` with D8's message; runbook "Update" line and the D7 row in `deploy/CLAUDE.md`; migration test (backfill; a case clash and a folder/file clash each stop at 0004) | `server/migrations/versions/0005_folders_from_push_and_file_kinds.py`, `server/app/modules/{projects,files,builds,runs}/models.py`, `server/app/modules/{projects,files}/repository.py`, `server/app/cli.py`, `scripts/prod/update.sh`, `deploy/CLAUDE.md`, `server/tests/integration/test_migration_0005.py` | D3, D5.5, D8 | `uv run pytest tests/integration/test_migration_0005.py` (Postgres of `deploy/compose.test.yaml`); shellcheck on `update.sh` (as plan 004 T7); `names check` on the local stack's data prints "no names differ only in letter case" | [x] | 2026-12-19: `uv run pytest tests/integration/test_migration_0005.py tests/integration/test_migration_0004.py` 11 passed (backfill of keys and kinds; folder, file and folder/file clashes each stop at 0004 and `names check` lists them; `--project`; downgrade); all integration 197 passed; shellcheck on `update.sh` OK; `names check` in the built server image (`docker compose run --rm --no-deps server python -m app.cli names check`, against the test database) printed "no names clash (letter case, folder and file)", exit 0. Production precheck of §0: run 2026-12-19 by the agent over SSH with the owner's approval in the prompt ("bạn có thể truy cập vào db prod để check nhanh"), read-only transaction: `(0 rows)`; prod at `0407c64`, alembic 0004, 1 project, 3 folders, 10 file versions, 4 runs, 27 blobs all on the remote; no project without an owner or root, no orphan folder, no file under a wrong folder, no non-NFC name, no blob without a record, no revision gap |
| T7 | Projects: `structure.py` (`FolderRule`, `FolderIndex`, `FOLDER_RULES` in the order clash → kind clash → `creation_allowed`, `inherited_types`, `MAX_NEW_FOLDERS`, `LiveFileLookup`); `folders_service.py` (folder use cases moved, project lock, `create_folder` with missing parents as D5.2, `add_folders` in the caller's transaction, `created_in_revision`, `IntegrityError` → `folder_exists`); `services.py` wires `folders` with the `live_files` lookup and gives it to `FilesService`; `FilesService.live_paths_by_key` and its repository query; `service.py` `create(push_creates_folders)`, `update_settings` (no activity when unchanged); `PATCH /projects/{p}` (`extra="forbid"`); schemas (`push_creates_folders`, `created_revision`, `is_open` deprecated); MCP `get_project` field and description; snapshots; tests | `server/app/modules/projects/{structure,folders_service,service,schemas,problems}.py`, `server/app/modules/files/{service,repository}.py`, `server/app/api/routes/projects.py`, `server/app/services.py`, `server/app/mcp/tools_files.py`, `contracts/openapi.json`, `contracts/mcp-tools.json`, `web/src/api/api-types.ts`, `server/tests/unit/test_folder_structure.py`, `server/tests/integration/test_folders_explicit.py` (I17) | D2.1, D2.2 (class table), D4.2, D4.3, D5.1 table, D5.2, D5.6, D10.6–D10.8, D10.14–D10.16, D10.19 | unit tests incl. R4 and the rule order; integration: explicit creation matrix (role × setting, statuses of D2.2), `a/b/c` makes its parents, a folder where a live file is → 409 `name_kind_clash`, a member cannot change the setting, `PATCH` unknown field 422, `init_structure` with two keys refused; dependency step green (no `projects → files` import); contract snapshot step green | [x] | 2026-12-19: unit `test_folder_structure.py` (R4, order, the D5.1 table as 8 cases, clashes before `creation_allowed`); integration `test_folders_explicit.py` 6 (parents with inherited types, `folder_exists` / `name_case_clash` / `name_kind_clash` 409, root and bad path 422, member 403 `folder_creation_not_allowed` with the setting off and owner 201, `init` with two spellings 409 then parents made, `structure_exists`, setting create/read/PATCH: member 403, unknown field 422, unchanged value records nothing); `test_membership_access.py` covers `PATCH`; snapshots written, `npm run gen:api`; `python scripts/check.py --full` PASS on every step (module edges, contracts, 224 integration); e2e S1–S16 GREEN (S10 turns the setting off to prove the refusals); reviewer findings fixed (I17–I20) |
| T8 | Push creates folders: `push_rules.py` (`PUSH_RULES` as D5.1 step 4, `PUSH_BATCH_RULES`); `plan_push` with `PushPlan.new_folders`; `push_content.py` (kind, text by encoding); `FilesService.push` flow D5.1 with `add_folders`; `created_folders` in REST and MCP, also on a retry of a stored push; `kind` in tree and versions; activity summary; MCP server `INSTRUCTIONS` (D4.3) and `contracts.py` writing them into `mcp-tools.json`; MCP `push_files` and `list_files` descriptions; snapshots; `test_domain.py` updated (`listed_twice`, setting off); tests | `server/app/modules/files/{push_rules,domain,push_content,service,repository,schemas,problems}.py`, `server/app/mcp/{server,tools_files}.py`, `server/app/contracts.py`, `contracts/openapi.json`, `contracts/mcp-tools.json`, `web/src/api/api-types.ts`, `server/tests/unit/test_push_rules.py`, `server/tests/unit/test_domain.py` (push tests moved out, I17), `server/tests/integration/test_folders_from_push.py`, `server/tests/integration/test_files.py` | D5.1, D4.2, D4.3, D10.2, D10.13, D10.17, D10.20 | unit (every rule, R4; kind clashes; tombstone frees a name; misspelt `logs/` with the setting off → `name_case_clash`); integration: S1–S3 over REST and MCP, dry run lists folders, setting off refused with `outside_structure`, case clashes (folder, live file, inside one push), a file where a folder is, 201 folders refused, injected failure after `add_folders` stores nothing, retry answers the same `created_folders`; `/mcp-tool-design` review of the two descriptions and the instructions | [x] | 2026-12-19: unit `test_push_rules.py` (every rule of `PUSH_RULES` and `PUSH_BATCH_RULES`, R4, kind clashes both ways, tombstone frees a name, misspelt `logs/` with the setting off → `name_case_clash`, refusal cause); integration `test_folders_from_push.py` 15 (S1–S3: owner and member create nested folders with inherited types, `created_revision`, activity "created N folders"; dry run lists folders; setting off → `outside_structure` for both roles; case clashes with a folder, a live file and inside one push; file where a folder is; deleted file frees its name; 201 folders refused, 200 accepted; injected failure after `add_folders` stores nothing; retry answers the same `created_folders`; two concurrent pushes into one new folder; `kind` in tree and versions); MCP `test_push_files_creates_folders_and_get_project_shows_the_setting`; `/mcp-tool-design` review done (I15); `check.py --full` PASS, unit 199, integration 224 (incl. retry order with two branches, setting turned off during staging, racing `PATCH`es, 20 000 keys in one push, bad types refused before any insert); e2e S1–S16 GREEN |
| T9 | Records: module `records` (`RecordPolicy`, `RECORD_RULES`, `check_record_files`, catalog `records`, `RecordIntake`, `RecordReader`); builds and runs use it (no import of each other's constants), `kind`, build `line_count`, run `errors_counted`, run limit 100; `GET …/builds/{v}/files/{name}/lines`; `not_readable` on archives and binaries; MCP `list_builds`, `list_runs`, `read_run_log`, `push_run` fields and descriptions; snapshots; `runs/service.py` split below 300 lines; tests | `server/app/modules/records/{__init__,domain,problems,intake,reading,schemas}.py`, `server/app/modules/builds/{service,schemas,repository}.py`, `server/app/modules/runs/{service,schemas,presenting}.py`, `server/app/modules/files/{problems,push_rules}.py`, `server/app/shared/problems.py`, `server/app/api/{uploads,routes/builds_runs}.py`, `server/app/mcp/{tools_runs,presenters}.py`, `server/app/services.py`, `contracts/openapi.json`, `contracts/mcp-tools.json`, `web/src/api/api-types.ts`, `clients/claude-code-plugin/{CHANGELOG.md,skills/dev-hub/SKILL.md}`, `server/tests/unit/{test_record_rules,test_error_shape}.py`, `server/tests/integration/{test_record_files,test_record_files_edges}.py`, `server/CLAUDE.md` | D5.3, D4.2, D4.3, D10.3 | unit (every rule, R4); integration: kinds of exe, zip, md, UTF-16 log; build file lines; zip-only run `errors_counted` false; `read_run_log` and REST lines on an archive → `not_readable` with the pull command; separators, case clash and 101 files refused with all problems; dependency step green | [x] | 2026-12-19: server unit 220 passed (`test_record_rules.py`: every rule, R4, policies, refusal words, `listed_twice`, a non-plain name gets one problem); integration `test_record_files.py` + `test_record_files_edges.py` + `test_builds_runs.py` + `test_membership_access.py` + `test_error_envelope.py` 25 passed (kinds of exe, zip, md, UTF-16 log; build lines with `from` and grep; `not_readable` on REST and MCP with the pull command; zip-only run `errors_counted` false; 100 files taken, 101 refused; separators, case clash, MCP `push_run` clash refused, nothing stored; a run with no file; a pre-0005 build row measured once); a user with no role gets 404 on the new route (`test_membership_access.py` walks every route); `check.py --full` GREEN 24/24; contracts additive. Reviewer: 2 blockers, 6 should-fix, 4 nits, all fixed or recorded (I24–I28) |
| T10 | Plugin 0.3.0: `collect_record_files` (folder, missing path, case clash; zip command per system) for `publish-build` and `push-run`, nothing uploaded on a problem (exit 2); `push` prints created folders; `mkdir --open` removed; skill text; changelog | `clients/claude-code-plugin/devhub_cli/{record_files,commands_builds_runs,commands_files,main}.py`, `clients/claude-code-plugin/.claude-plugin/plugin.json`, `clients/claude-code-plugin/CHANGELOG.md`, `clients/claude-code-plugin/skills/dev-hub/SKILL.md`, `clients/claude-code-plugin/tests/test_record_files.py`, `clients/claude-code-plugin/tests/test_folder_commands.py` | D4.4, D9.3 | plugin unit tests: each refusal (`folder_given`, `path_not_found`, `name_case_clash`) on Windows and POSIX names, the fake hub receives no request; `push` prints created folders; `mkdir --open` exits 2 | [x] | 2026-12-19: `python -m unittest discover -s tests` 64 OK (`test_record_files.py`: `folder_given` with the Windows and POSIX zip commands, `path_not_found`, `name_case_clash` and a name given twice, all listed at once, the CLI exits 2 and `Client.multipart` is never called, `--json` carries the problems; `test_folder_commands.py`: `created folders:` / `folders to create:` printed, nothing without the field, `mkdir --open` exits 2, `mkdir` sends no `is_open`); `claude plugin validate` passed; e2e S7 passes the log file (a folder is refused now). Committed before T9 (I21) |
| T11 | Web trees: `tree-model.ts` (`treeFromPaths`, `treeFromBuilds`, `treeFromRuns`) with tests; `Tree.tsx` renders nodes only; `ProjectTreeHeader`; `FileKindPanel` (archive, binary); Files (markers, `new · rN`), Builds (project tree, `?version=&file=`, text file lines, Kind column), Runs (grouped by build then `no build`, `–` when not counted, panel for archives) as mockup round 2; stories | `web/src/lib/tree-model.ts`, `web/src/lib/tree-model.test.ts`, `web/src/components/ui/{Tree,ProjectTreeHeader,FileKindPanel}.tsx`, `web/src/features/files/{files-page,file-viewer}.tsx`, `web/src/features/builds/{builds-page,build-detail}.tsx`, `web/src/features/runs/{runs-page,runs-explorer}.tsx`, `web/src/api/use-builds-runs.ts` | D5.7, D10.9 | `npm run test`, `npm run typecheck`, `npm run lint` (in `web/`); step "one place per decision" (R10) green; browser against round 2 (T16) | [x] | 2026-12-19: web unit tests pass (`tree-model.test.ts`, Tree tests in `ui-components.test.tsx`); typecheck, lint, Storybook build green; R10 green (`runs-explorer.tsx` renders `Tree`); browser at 1440 px on the dev stack (`test-output/005-check/`): Builds overview with Kind column, Markdown release notes, archive panel with `devhub pull-build`; Runs grouped by build, `–` when not counted, archive panel with `devhub pull-run`, the agent hint offers only the pull command for a non-text file; dark mode. Full mockup comparison at T16 |
| T12 | Web structure: Structure panel switch (owners), `Created by` column, no open column; folder dialog without the open flag, server problem under the path; new-project dialog with the setting (default on); tests | `web/src/features/projects/{structure-panel,folder-dialog,projects-page}.tsx`, `web/src/api/use-projects.ts`, `web/src/features/projects/structure-panel.test.tsx` | D5.7, FR-13 | `npm run test`; a member sees no switch (rendered from the API's permissions) | [x] | 2026-12-19: `structure-panel.test.tsx` 3 passed (owner switch sends `PATCH {push_creates_folders: false}`, a member sees on/off and no switch, the server's case-clash cause and fix shown under the path with `aria-invalid`); browser: switch, `Created by` column, no open column, the clash refusal under the path in the dialog |
| T13 | E2E: `scenarios_records.py` with S17 (folders from a push) and S18 (files of builds and runs) as D9.5; S10 asserts cause and fix on every refusal; `s11-review.spec.ts` covers the new screens, light and dark, console clean; `e2e.py` runs S17 and S18 | `scripts/e2e_support/scenarios_records.py`, `scripts/e2e_support/scenarios.py`, `scripts/e2e.py`, `web/e2e/s11-review.spec.ts` | D9.5 | `python scripts/e2e.py` GREEN (S1–S18) | [x] | `e2e.py` GREEN 2026-12-19: S17 (member push creates `Logs/E2E-1/notes`, setting off refuses `[outside_structure]` with a fix, `[name_case_clash]`, `devhub push` and `mkdir`), S18 (kinds, bytes, build lines, zip-only run `errors_counted` false and `read_run_log` refused with `devhub pull-run N`, UTF-16 grep, folder given exits 2), S10 cause and fix on every refusal, S11 light and dark (`test-output/s11/`) |
| T14 | Scenario evals by hand (D9.6): `agent-user` read of the changed tool descriptions; the two scenario files; headless sessions with only the dev-hub MCP on the local stack; transcripts in `test-output/evals/`; description fixes and a re-run when one fails | `evals/scenarios/findings-in-a-new-ticket-folder.md`, `evals/scenarios/recover-from-refusals.md` | D9.6 | both PASS within their turn limits; misuse listed | [x] | `agent-user` read (I30); `evals/scenarios/findings-in-a-new-ticket-folder.md`: pass, 3 calls, 0 refusals, `Logs/DEMO-142/findings.md` (it listed `logs` first and got nothing: fixed by I29); `recover-from-refusals.md`: pass, `Logs/DEMO-143/notes.md` first try, one `read_run_log` refused, answer names `devhub pull-run 1` and says the 0 count means nothing. Sonnet, only the dev-hub MCP, transcripts `test-output/evals/` |
| T15 | Docs and the rename: `CLAUDE.md` (working folder line), `docs/STATE.md`; glossary (build, run, archive, kind, folder, open folder deprecated, "Pushes create folders", name key); `docs/architecture.md` (module `records`, rule lists, content kind, the error model and envelope, D1.1 extension table); `docs/security.md` (D6 rows); README status (deployed); `server/CLAUDE.md`, `web/CLAUDE.md`, `clients/CLAUDE.md` (`SERVER_VERSION` 0.3.0 moved to T18); `docs/roadmap.md` backlog (rename of folders, envelope in OpenAPI) | `CLAUDE.md`, `docs/STATE.md`, `docs/glossary.md`, `docs/architecture.md`, `docs/security.md`, `README.md`, `server/CLAUDE.md`, `web/CLAUDE.md`, `clients/CLAUDE.md`, `docs/roadmap.md` | D1.1, D6, FR-15 | `git grep -n "claude-cloud" -- . ":!docs/journal" ":!plans/005-project-trees-and-sub-folders"` prints nothing (AC-11); `python scripts/check.py` green | [x] | CLAUDE.md, glossary, architecture (records, Errors, Where a new rule goes, Which code runs), security, README, roadmap, `clients/`, `deploy/` and code-folder CLAUDE.md files; AC-11 grep clean but the owner action in `docs/harness.md` §6 (leftover folders) |
| T18 | Which code runs (FR-16, D4.2 meta, D4.4, D4.5, D8): `MetaOut` with `commit` and `Settings.commit` (validated); Dockerfile `ARG`/`ENV`/`LABEL` after every `COPY`; compose build argument and image tags 0.3.0; `start.sh` exports the commit and checks the answered one; `update.sh` exports it before `build server`; `e2e.py` passes it and S1 asserts it; `smoke_prod.py` prints it and takes `--commit`; `version_checks.py` with a passing and a failing sample; `SERVER_VERSION` and the versions in `pyproject.toml`, `package.json` and their lock files 0.3.0; web `formatServerVersion` in the rail and the sign-in frame; `devhub status` prints the commit, `--json` `server_commit`; plugin 0.3.1 with `CHANGELOG.md`; snapshots and `api-types.ts` regenerated; runbook `deploy/CLAUDE.md` "Update" says the deploy checks the commit | `server/app/config.py`, `server/app/api/routes/system.py`, `server/Dockerfile`, `compose.yaml`, `scripts/prod/start.sh`, `scripts/prod/update.sh`, `scripts/e2e.py`, `scripts/e2e_support/scenarios.py`, `scripts/smoke_prod.py`, `scripts/checks/version_checks.py`, `scripts/checks/tests/test_version_checks.py`, `scripts/check.py`, `server/pyproject.toml`, `server/uv.lock`, `web/package.json`, `web/package-lock.json`, `web/src/lib/server-version.ts`, `web/src/lib/server-version.test.ts`, `web/src/components/layout/Rail.tsx`, `web/src/features/auth/sign-in-frame.tsx`, `clients/claude-code-plugin/devhub_cli/commands_files.py`, its test, `clients/claude-code-plugin/.claude-plugin/plugin.json`, `__init__.py`, `clients/claude-code-plugin/CHANGELOG.md`, `contracts/openapi.json`, `web/src/api/api-types.ts`, `deploy/CLAUDE.md`, `server/tests/unit/` (settings), `server/tests/integration/` (meta with and without a commit) | D8, D10.21–D10.24 | unit: an empty commit is `None`, `zz12345` and `abc` refused, `c650089` kept; integration: meta answers `commit` `null` by default and the value when set; `version_checks` samples; web test of the three cases; plugin test of `status` with and without a commit; `shellcheck scripts/prod/*.sh`; `python scripts/e2e.py` S1 asserts the commit; `python scripts/check.py --full` green | [x] | 0.3.0 server, web, images; `MetaOut.commit`; Dockerfile ARG/ENV/LABEL; `start.sh` checks the answered commit; `smoke_prod.py --commit` (prefix); `version_checks.py` with lock files (I31, I32); plugin 0.3.1 `devhub status` shows the commit; S1 asserts the commit; shellcheck OK |
| T16 | Verify and review: `check.py --full`; `e2e.py`; browser check of Builds, Runs, Files, Projects at 1440 px light and dark against round 2, screenshots looked at, console read; `reviewer` subagent on `main..develop` (the deployed `c650089..HEAD`; ADR 0016 leaves no work branch, I23) (contracts, uploads, migration); fixes; AC evidence; steps for the owner (T17) written in §2 | the files the review names | D9, D11 | AC-1 to AC-9, AC-11 to AC-13 (local part) | [x] | `check.py --full` GREEN 25/25; `e2e.py` GREEN (S1–S18, S11 light and dark); browser at 1440 px vs round 2 (Builds, Runs, Structure, dialog; `test-output/005-check/`); reviewer on `c650089..` working tree: 0 blockers, 2 should-fix and 5 nits fixed, 2 accepted (I27, I32) |
| T17 | **owner**: ask for `main` to take `develop` (`--ff-only`), push; on the VPS `update.sh` (it runs `names check` first), `smoke_prod.py https://dev-hub.cloud`, plugin 0.3.1 on `dev-pc` and `test-pc`, a push into a new ticket folder from Claude Code; the web rail shows `0.3.0 · <deployed commit>` (AC-13). After the deploy every existing project has "Pushes create folders" on (D8); turn it off per project in Projects → Structure where it is not wanted | — | D8 | AC-10, AC-13 | [ ] | |

## 2. Verification

| AC | How | Who |
|---|---|---|
| AC-1, AC-2, AC-3 | e2e S17; integration `test_folders_from_push.py`; S11 web walk (`new · rN`, dialog clash) | agent |
| AC-4, AC-5, AC-6 | e2e S18; integration `test_record_files.py`; plugin `test_record_files.py`; S11 (archive panel, release notes) | agent |
| AC-7 | mypy step; `test_problem_catalogs.py`; `test_error_envelope.py`; S10 and S17 assert cause and fix; CLI and web shown in screenshots | agent |
| AC-8 | Browser at 1440 px light and dark against `mockups/005-project-trees-and-sub-folders/round-2/`; screenshots in `test-output/s11/`; console clean | agent |
| AC-9 | Scenario evals of T14 | agent |
| AC-10 | Production steps of T17 | owner |
| AC-11 | `git grep -n "claude-cloud" -- . ":!docs/journal" ":!plans/005-project-trees-and-sub-folders"` | agent |
| AC-12 | `python scripts/check.py --full`, `python scripts/e2e.py`, reviewer | agent |
| AC-13 | e2e S1 (commit), `version_checks.py` samples, web rail; production part in T17 | agent, owner |

Steps for the owner (T17), in order; each step's expected result in brackets:

1. Ask for the release: the agent runs `git checkout main && git merge --ff-only develop && git checkout develop`
   [fast-forward from `c650089`; no merge commit].
2. On the PC: `git push origin develop main` [CI green on both].
3. On the VPS: `cd ~/dev-hub && sh scripts/prod/update.sh` [backup made; `names check` prints no clash; "dev-hub is
   up: https://dev-hub.cloud (commit <new>)"; no migration runs, 0005 is already applied].
4. On the PC: `python scripts/smoke_prod.py https://dev-hub.cloud --commit <new>` [GREEN; line 4 reads
   `4 /api/v1/meta (0.3.0 · <new>)`].
5. Web, signed in: the rail shows `0.3.0 · <new>`; Builds and Runs show project trees; Projects → Structure shows
   the switch "Pushes create folders" on for `fanatec-core` (turn it off there if pushes must not create folders).
6. On `dev-pc` and `test-pc`: update the plugin to 0.3.1 (`claude plugin update dev-hub`, then restart Claude Code);
   `devhub status` [`Server https://dev-hub.cloud (version 0.3.0, commit <new>) as …`].
7. From Claude Code on one device: ask the agent to write findings for a new ticket into `Logs/<ticket>/` [the push
   answers `created_folders`; the folder appears in Files with `new · rN`].

Build files published before 0005 without a known text extension (`README`) stay "binary" until re-published (I27).

## 3. Decided during implementation

- I1 (agent, T1): each rule of `single_place_checks.py` waits for the file that owns its decision: R3 for
  `shared/content_kind.py`, R8 for `shared/names.py`, R10 for `web/src/lib/tree-model.ts` (not `Tree.tsx`, which
  exists: `runs-explorer.tsx` renders its own `role="tree"` today and is moved onto `Tree` in T11). D2.3 said "a check
  whose target file does not exist yet passes"; this names the target per rule. Decided by: agent.
- I2 (agent, T1): the owner approved the plan in words ("good, giờ implementation e2e full plan này") and did not
  name who runs the production precheck of §0; the agent implements T6 locally and asks the owner to run the
  read-only query; the stop point holds before T17 at the latest (a clash then needs a data step designed with the
  owner, D11). Decided by: agent.

- I3 (agent, T2): the MCP SDK puts `Error executing tool <name>: ` before a `ToolError` text, so an agent reads
  `Error executing tool push_files: push_refused: <cause>` then `Fix: …` and the problem lines; D4.3's lines follow the
  prefix unchanged. Not ours to remove (the SDK's `tools/base.py`). Decided by: agent.
- I4 (agent, T2): every method under `/api` reaches the catch-all route of `routes/system.py`, so REST never answers
  405; a wrong method is `not_found` with the fix "Check the path against /api/docs." The 405 text of `api/errors.py`
  stays for paths outside `/api`. Decided by: agent.
- I5 (agent, T2, a bug found by `test_error_envelope.py`, older than plan 005): a 500 named the request id `-`,
  because the last-resort handler runs outside `RequestLogMiddleware` after its context variable is reset. The
  middleware now also keeps the id in `scope["state"]`, and the 500's fix and log line carry it. Decided by: agent.
- I6 (agent, T4): web forms show errors through one component, `components/ui/ErrorText.tsx` (cause, fix, problems),
  used by `ErrorState` and every form's failure note, so a form never prints `message` by hand. The plugin prints
  `error: ` instead of `devhub: ` before every error, server or local (D4.4 asked it for server errors; one prefix for
  both reads better). Decided by: agent.

- I7 (agent, T6): the new constraint and index follow the naming convention of `infra/db.py`
  (`uq_folders_project_id_path_key`, `ix_file_versions_project_id_path_key`, `ck_<table>_kind`) instead of the names
  written in D3, so model and migration agree without explicit names. Decided by: agent.
- I8 (agent, T6): clash lines read `project: Logs/ (folder) vs logs/ (folder)` (D5.5 wrote `≠`): a Windows console
  could not print `≠` and the check crashed in the test; `names check` also prints any path character safely. Decided
  by: agent.
- I9 (agent, T6): kind backfill of `run_files` uses the measured `is_text` before names (a `.log` that was not text
  stays `binary`); file versions without stored text fall back to names (a large `.log` is `text`). New rows get their
  kind from `sniff`: project files from T6 on, run files from T6 on (`scan_text_file`), build files in T9. Decided by:
  agent.
- I10 (agent, T6): `names check` reads through `infra/names_report.py` (plain `text()` queries, the only SQL outside a
  repository, as D5.5 asks); the migration tests' helpers moved to `tests/integration/migration_support.py`, and the
  0004 tests downgrade to 0004 before testing a refused downgrade (head is now 0005). Decided by: agent.
- I11 (agent, T7): `outside_structure` lives in the projects catalog, not files (D2.2 table): `structure.py`'s
  `creation_allowed` decides it and projects never imports files. Code and texts unchanged. Decided by: agent.
- I12 (agent, T7): `folders:init` on a project that has folders answers the new code `structure_exists` (a plain
  message before; used twice: the check and the race after the lock). Decided by: agent.
- I13 (agent, T7): the open flag is no longer enforced: `member_may_create_folder` is removed and `creation_allowed`
  is the one rule. Integration tests that prove a member refusal now turn the setting off first
  (`helpers.set_creates_folders`, which also exercises `PATCH /projects/{p}`); the "open folder" test became
  `test_member_creates_folders_as_the_project_setting_says`. Decided by: agent.
- I14 (agent, T8): the push refusal cause follows D4.3 ("1 of 2 paths has a problem; nothing was stored."); a
  problem of the whole push (`too_many_new_folders`, no path) answers "The push as a whole has a problem; nothing
  was stored."; the fix says "push again with the same arguments" because REST and MCP share it. Decided by: agent.
- I15 (agent, T8, `/mcp-tool-design` review): `push_files` also says the dry-run plan includes `created_folders`, so
  the agent shows the user the folders a typo would create before storing. Decided by: agent.
- I16 (agent, T8): `FileEntry.kind` and `FileVersionOut.kind` are the `ContentKind` enum (an `enum` in the schema).
  The web hook `useCreateProject` sends `push_creates_folders: true` unless told otherwise (the generated types make
  defaulted fields required); the dialog's control comes with T12. Decided by: agent.
- I17 (agent, T7–T8, review): tests are split by the size rule: push in `test_folders_from_push.py`, explicit
  creation and the setting in `test_folders_explicit.py`; the push tests of `test_domain.py` moved to
  `test_push_rules.py` (rewritten for `PushContext`). R7 in `tech-design.md` names both files. Decided by: agent.
- I18 (agent, T7–T8, review): decisions under the project lock use the setting as it is under the lock
  (`ProjectsService.lock_current`; `ProjectsRepository.lock` answers the row with `populate_existing`); `PATCH` compares
  and answers that row. A push that staged while an owner turned the setting off no longer creates folders. The role
  is not read again under the lock, as for every write today (§4). Decided by: agent.
- I19 (agent, T8, review): a push answers `files` and `created_folders` in code-point path order, on the first call
  and on a retry (`COLLATE "C"`), so the same call gives the same answer (D10.17). This also fixes the order of
  `files` on a retry, which differed before this plan. Decided by: agent.
- I20 (agent, T7–T8): the live file lookup runs in chunks of 10 000 keys (2000 deep paths could exceed the 32767
  parameters asyncpg binds); folder types are checked before the lock and before any insert. Decided by: agent.
- I21 (agent, T10): the plugin 0.3.0 is committed before T9 (it works with a 0.2.0 server); the skill names no run
  file limit until T9 raises it to 100. Decided by: agent.
- I22 (owner, 2026-12-19): G1–G4 and T10 were deployed before the plan ends ("lên vps run migration rồi test thử luôn
  đi. deploy luôn"); afterwards the owner chose option B for "which code runs" ("tôi chọn B, bổ sung thêm vào plan 005
  đi"): FR-16, AC-13, T18, D10.21–D10.24. The plugin after the deploy ships as 0.3.1 (D10.24, agent).
- I23 (agent, 2026-12-19, review of the plan before T9; owner "OK good … tiếp tục hoàn thiện plan này"): the build lines
  endpoint takes the query `from`, as the runs' lines endpoint does (the plan said `from_line`; both answers say
  `from_line`), so one `RecordReader` serves two endpoints with one name; T16 reviews `main..develop`, since
  ADR 0016 left `develop...HEAD` empty; §2 gained AC-13; the status line and the size note of `requirements.md`
  say what happened. Decided by: agent.
- I24 (agent, T9): a run may hold no file (`run_policy` `min_files` 0; a build needs 1). `POST /runs` never had a
  minimum and MCP `push_run`'s `logs` is optional since 0.1.0, so a minimum of 1 would break a contract (rule 6). FR-6
  says "1 to 100": the owner confirms 0 to 100 (open question of the T9 report). Test `test_a_run_may_hold_no_file`.
  Decided by: agent.
- I25 (agent, T9, reviewer finding 5): "the same name twice in one call" has one code, `listed_twice`, moved from the
  `files` catalog to `COMMON` (`{name} is listed twice in the same {call}.` / `List each {item} once.`): a push, a
  build and a run give it; D2.2's records table gains it. The code a client reads is unchanged for pushes. Decided by:
  agent.
- I26 (agent, T9): the code differs from D5.3 in shape, not in behaviour: `RecordPolicy` also carries `min_files` and
  `pull_command` (the refusal names the command of its record); `RecordReader.lines(…, policy, key, …)` takes the
  policy and the record's key instead of a ready `pull_command`; `refusal()` (one problem → its own words, else
  "{n} of the {m} files…") and `not_readable()` live in `records/domain.py`; the run presenting moved to
  `runs/presenting.py` (keeps `runs/service.py` under 300 lines); `LogLine` moved to `records/schemas.py` (the schema
  name in the contract is unchanged); `api/uploads.py` no longer cuts a name to its last part, so the rules refuse
  `logs/a.log` (FR-6; python-multipart itself still cuts an absolute Windows name such as `C:\out\a.log`, which the
  CLI and browsers never send). `no_case_clash` skips names that are not plain: one problem per name, and no control
  character reaches a clash text. Decided by: agent.
- I27 (agent, T9, reviewer findings 3 and 4; corrected after the T16 review): a build file recorded before plan 005
  has no line count and the kind migration 0005 guessed from its name. A stored archive or binary kind is refused
  without touching its blob. A row stored as text without a line count is measured from its content on its first
  read and the measure is kept (`BuildsRepository.set_measure`): a real text file is read, binary bytes behind a text
  name are refused as binary, and no file is scanned twice. A text file whose name had no known extension (`README`)
  was set to binary by the migration and stays refused: re-publish it (tech design risk "Old rows with a guessed
  kind"; a marker column to tell those rows apart is a schema change, not taken). Test
  `test_a_build_file_recorded_before_plan_005_is_measured_once`. Decided by: agent.
- I28 (agent, T9, reviewer finding 12): reading a build or run file takes its exact stored name, as the run lines
  route did before; a wrong spelling is a 404 whose fix lists the file names. "Names ignore letter case" is about
  clashes when files are stored. Reading build lines records no activity (reads never do). Decided by: agent.
- I29 (agent, T14, eval `findings-in-a-new-ticket-folder`): `list_files` and `GET …/tree` take a folder in any
  letter case (the filter compares `path_key` with `name_key(folder)`): the eval agent asked for folder `logs` and got
  no file and no hint while `Logs/` held two tickets. Names ignore letter case everywhere (D10.4); no contract change.
  Test `test_list_files_takes_a_folder_in_any_letter_case`. Decided by: agent.
- I30 (agent, T14, `agent-user` read): three descriptions say what the eval reader got wrong or could not know:
  `push_files` (a path that differs only in letter case is refused with `name_case_clash`, whose fix names the
  existing spelling; a dry run does not use up its `client_key`), `list_builds` (no tool reads a build's file
  content: `devhub pull-build <version>`; the notes are often the release notes). Not taken: a `version` filter on
  `list_builds` and the CLI's argument forms in the instructions (contract additions: backlog). Decided by: agent.
- I31 (agent, T18): the version check is registered in `scripts/checks/code_checks.py` (where `check.py` takes its
  steps), not in `scripts/check.py`; `RecordFilesRefused --json` carries `fix` too (plugin 0.3.1), so S18 checks the
  CLI's own refusals for a fix like the server's. Decided by: agent.
- I32 (agent, T16 review): accepted as they are: `MetaOut` lives in `api/routes/system.py`, since `/api/v1/meta`
  belongs to no module and has no service (moving it would create a module for one model); S17 checks
  `created_folders` in `devhub push --json` and the printed `created folders:` line is covered by the plugin's unit
  test `test_folder_commands.py`. Fixed from the same review: the version check covers `uv.lock` and
  `package-lock.json`; S11 allows exactly one 409 (`name_case_clash`) and only around the dialog's Save;
  `smoke_prod.py --commit` compares as prefixes (another clone's `--short` length); `start.sh` names a missing meta
  answer; the Structure switch waits for the project's answer; `kindLabel` moved to `FileKindPanel.tsx`; I27 and its
  test describe what migration 0005 really left. Decided by: agent.

## 4. For a later plan

- Read the caller's role again under the project lock (today every write uses the role `require` read; I18).
- A retry of a stored push answers only the files it stored, not the `unchanged` entries of the first answer.
- Describe the error envelope in the OpenAPI document (`contracts/openapi.json`), so generated clients type it.
- Rename and move folders and files (backlog), which would let an owner tidy folders created by typos.
- Plan 004 `requirements.md` still names Cloudflare DNS and daily Akamai backups (reported 2026-12-18); fixed when
  plan 004 closes.
