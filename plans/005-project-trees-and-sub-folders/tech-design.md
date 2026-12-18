# Plan 005: Folders from a push, files of builds and runs, project-rooted trees, errors that say why and how — Tech design

Read with requirements.md. Every section D<n> is covered by tasks in tasks.md.

## D1. Overview

The owner expects these features to grow ("sẽ càng lúc càng phức tạp hơn"). The design therefore does not add
branches to the existing functions; it turns each decision into **one place with an ordered list of small parts**,
and every list is held by a check or a test.

```
 adapters (thin)          application services                         pure rules (no I/O)
 ───────────────          ────────────────────                         ───────────────────
 REST routes ─┐           ProjectsService  project settings, lock      projects/structure.py
 MCP tools ───┤           FoldersService   folders, add_folders ──────▶  FolderIndex, FOLDER_RULES
 (web, CLI    │           FilesService     push orchestration ──────▶  files/push_rules.py
  call REST)  │                │  uses FoldersService.add_folders        PUSH_RULES, PUSH_BATCH_RULES
              │           BuildsService ┐                                records/domain.py
              │           RunsService   ┴▶ RecordIntake, RecordReader ─▶  RecordPolicy, RECORD_RULES
              │                               │ sniff + scan                shared/content_kind.py
              │                               ▼                             DETECTORS (zip, 7z, rar, gzip,
              │                          storage, infra/text_files          BOM, NUL, UTF-8)
              │                                                             shared/names.py  name_key()
              ▼
   one error envelope ◀── AppError(cause, *, fix, problems) ◀── Problem ◀── catalogs: shared/problems.py (common)
   REST json · MCP text · CLI · web                                         + modules/<m>/problems.py
```

What is new, in one line each:
- **Errors**: every application error is `AppError(cause, *, fix, problems=())`; reasons come from **problem
  catalogs** (one per module, plus a common one) so the same cause and fix text reaches REST, MCP, CLI and web.
- **Folders from a push**: the push plan runs an ordered tuple of pure rules; the missing folders it decides on are
  inserted by `FoldersService.add_folders` in the push's own transaction, under the project lock.
- **Files of builds and runs**: a new table-less module `records` owns the rules of "the files of one call"
  (`RecordPolicy`, `RECORD_RULES`), the intake (store, sniff, scan) and the reading of text slices; `builds` and `runs`
  use it and stop sharing constants with each other.
- **Content kind**: `shared/content_kind.py` is the only place that decides text / archive / binary and the text
  encoding, for project files, build files and run files alike.
- **Names**: `shared/names.py` `name_key()` (NFC + casefold) is the only comparison of names; it is stored as
  `path_key` and indexed.
- **Web**: one generic `Tree` fed by three model adapters (`treeFromPaths`, `treeFromBuilds`, `treeFromRuns`), one
  `ProjectTreeHeader`, one `FileKindPanel`.

### D1.1 Extension points (the answer to the owner's requirement 1)

| To add later | You add | You do not edit |
|---|---|---|
| A rule for a pushed file (e.g. a forbidden name, a per-folder quota) | a function in `files/push_rules.py`, its entry in `PUSH_RULES`, its spec in `files/problems.py`, its row in `test_push_rules.py` | `plan_push`, `FilesService`, adapters |
| A rule over the whole push (e.g. total size) | a function in `PUSH_BATCH_RULES` | the same |
| A rule for creating a folder (e.g. a per-folder lock, a depth limit) | a function in `FOLDER_RULES` (`projects/structure.py`) | the push rules, the web dialog code |
| A rule for the files of builds and runs (e.g. allowed types per project) | a function in `RECORD_RULES` | `BuildsService`, `RunsService` |
| A new kind of record (e.g. "evidence") | a `RecordPolicy` and its module using `RecordIntake` / `RecordReader` | `records` |
| A new content kind (e.g. `image` with a preview) | a `ContentKind` member, a detector in `DETECTORS`, a panel in `FileKindPanel` | every caller of `sniff()` |
| A new error reason | a `ProblemSpec` in the module's catalog | adapters, clients |
| A new tree in the web | a model adapter in `lib/tree-model.ts` | `Tree.tsx` |

## D2. Architecture and modules

### D2.1 Modules and files

| Path | New / changed | Owns |
|---|---|---|
| `server/app/shared/problems.py` | new | `ProblemSpec`, `Problem`, `Catalog`, the common catalog `COMMON` (codes used by several modules: `name_case_clash`, `invalid_name`) |
| `server/app/shared/errors.py` | changed | `AppError(cause, *, fix, problems=(), details=None)`, `AppError.of(problem)`, `message` = cause + " " + fix; subclasses unchanged (same codes and statuses) |
| `server/app/shared/names.py` | new | `name_key(path: str) -> str` = `unicodedata.normalize("NFC", path).casefold()` |
| `server/app/shared/content_kind.py` | new | `ContentKind` (`text`, `archive`, `binary`), `Sniffed(kind, encoding)`, `Detector`, `DETECTORS`, `sniff(head: bytes) -> Sniffed`, `decode(data, encoding)`; `SNIFF_BYTES = 8192` |
| `server/app/shared/text.py` | changed | `decode_text` removed (replaced by `content_kind`); line helpers stay |
| `server/app/infra/text_files.py` | changed | `scan_text_file(path, encoding)`, `read_line_slice(path, encoding, …)`; `_looks_text` removed |
| `server/app/modules/projects/structure.py` | new, pure | `FolderRule` (moved from `files/domain.py`), `FolderIndex`, `FolderCreation` context, `FOLDER_RULES`, `folder_creation_problem()`, `inherited_types()`, `MAX_NEW_FOLDERS = 200` |
| `server/app/modules/projects/problems.py` | new | catalog `projects` |
| `server/app/modules/projects/folders_service.py` | new | `FoldersService`: `folders`, `folder_rows`, `index` (a `FolderIndex`), `create_folder`, `init_structure`, `update_folder`, `delete_folder` (moved from `ProjectsService`), `add_folders` (in the caller's transaction) |
| `server/app/modules/projects/service.py` | changed | project use cases only: `create` (with `push_creates_folders`), `update_settings`, `require`, `lock`, `get`, `list_visible`, `delete_project`; returns `ProjectRef` with `push_creates_folders` |
| `server/app/modules/projects/models.py`, `repository.py`, `schemas.py` | changed | D3, D4 |
| `server/app/modules/files/push_rules.py` | new, pure | `PushItem`, `PushContext`, `PushState`, `ItemRule`, `PUSH_RULES`, `BatchRule`, `PUSH_BATCH_RULES` |
| `server/app/modules/files/domain.py` | changed, pure | `plan_push(items, ctx) -> PushPlan` (runs the rules, plans versions and new folders); `PushPlan.new_folders` |
| `server/app/modules/files/push_content.py` | new | checks each staged part against the manifest and turns it into `StoredContent` with `kind` (moved out of `service.py`, which is at 268 lines) |
| `server/app/modules/files/problems.py` | new | catalog `files` |
| `server/app/modules/files/service.py`, `reads.py`, `repository.py`, `models.py`, `schemas.py` | changed | push uses the rules, the folder creation and `push_content`; `live_paths_by_key`; `kind`, `path_key` |
| `server/app/modules/records/` | new module, no tables | `domain.py` (`RecordPolicy`, `build_policy()`, `run_policy()`, `RECORD_RULES`, `check_record_files()`), `problems.py` (catalog `records`), `intake.py` (`RecordIntake.stage()`), `reading.py` (`RecordReader.lines()`), `schemas.py` (`StagedFile`, `RecordFileRef`, `TextSlice`) |
| `server/app/modules/builds/*` | changed | uses `records`; `kind`, `line_count` on build files; `file_lines()` for FR-9 |
| `server/app/modules/runs/*` | changed | uses `records`; `kind` on run files; `errors_counted`; no import of `builds.service` constants |
| `server/app/api/errors.py` | changed | envelope `{code, message, cause, fix, details}` for every handler (D4.1) |
| `server/app/api/uploads.py` | changed | its errors get cause and fix |
| `server/app/api/routes/projects.py`, `files.py`, `builds_runs.py` | changed | `PATCH /projects/{p}`, folder routes call `services.folders`, build file lines route |
| `server/app/mcp/errors.py` | new | `format_tool_error(exc) -> str` (D4.3), used by `tool_errors` |
| `server/app/mcp/server.py`, `tools_files.py`, `tools_runs.py`, `presenters.py` | changed | descriptions, `push_creates_folders`, `created_folders`, `kind`, `errors_counted` |
| `server/app/services.py` | changed | `folders`, `records_intake`, `records_reader` properties |
| `server/app/cli.py` | changed | `names check` |
| `server/migrations/versions/0005_folders_from_push_and_file_kinds.py` | new | D3 |
| `clients/claude-code-plugin/devhub_cli/record_files.py` | new | `collect_record_files(paths, record, os_name)`: refuses folders, missing paths, case clashes; zip command per system |
| `clients/claude-code-plugin/devhub_cli/http.py`, `main.py`, `commands_*.py`, `output.py` | changed | `ApiError` with cause, fix, problems; printing; `mkdir` without `--open`; push prints created folders |
| `web/src/lib/tree-model.ts` | new | `TreeNode`, `treeFromPaths`, `treeFromBuilds`, `treeFromRuns` |
| `web/src/components/ui/Tree.tsx` | changed | renders `TreeNode[]` only (no path logic) |
| `web/src/components/ui/ProjectTreeHeader.tsx`, `FileKindPanel.tsx` | new | project root shelf; archive and binary panels |
| `web/src/lib/api.ts`, `components/ui/ErrorState.tsx` | changed | `ApiError.cause`, `.fix`, `.problems`; shown as cause and "Fix:" |
| `web/src/api/use-builds-runs.ts`, `web/src/api/use-projects.ts` | changed | `useBuildFileLines`, `useUpdateProject`, `push_creates_folders` on create |
| `web/src/features/{builds,runs,files,projects}/…` | changed | D5.7 |
| `scripts/checks/single_place_checks.py` | new (`architecture_checks.py` is at 196 lines) | R3, R5, R8, R10 of D2.3; tests in `scripts/checks/tests/test_single_place_checks.py`; registered in `code_checks.py` as "one place per decision (plan 005)" |
| `scripts/checks/dependency_checks.py` | changed | R6 |
| `scripts/prod/update.sh` | changed | names preflight (D8) |

### D2.2 The error model

```python
# server/app/shared/problems.py
@dataclass(frozen=True, slots=True)
class ProblemSpec:
    code: str      # snake_case, unique across every catalog
    cause: str     # str.format template: what is wrong and why, one or two sentences, ends with "."
    fix: str       # str.format template: the exact next step, imperative, ends with "."

@dataclass(frozen=True, slots=True)
class Problem:
    code: str
    subject: str   # the path, name or field it is about; "" when none
    cause: str
    fix: str
    def to_dict(self) -> dict[str, str]:  # REST item: {"path": subject, "code", "message": cause, "fix"}

class Catalog:
    def __init__(self, name: str, *specs: ProblemSpec) -> None   # raises on a duplicate code
    def problem(self, code: str, subject: str = "", **values: object) -> Problem  # KeyError on a missing value
    def specs(self) -> tuple[ProblemSpec, ...]

# server/app/shared/errors.py
class AppError(Exception):
    code = "internal"; status = 500
    def __init__(self, cause: str, *, fix: str, problems: Sequence[Problem] = (),
                 details: dict[str, Any] | None = None) -> None
    @classmethod
    def of(cls, problem: Problem, details: dict[str, Any] | None = None) -> Self   # one problem: its cause and fix
    @property
    def message(self) -> str        # f"{cause} {fix}", for clients older than 0.3.0
    def to_dict(self) -> dict[str, Any]   # {"code", "message", "cause", "fix", "details"} with details.problems
```

Rules of use:
- `fix` is a **required keyword**: the type checker refuses any `raise X("…")` without one (D2.3 R1).
- A refusal about one thing uses `X.of(CATALOG.problem(code, subject, **values))`; a refusal about several things
  (a push, a build's names) uses `X(cause, fix=…, problems=[…])` whose cause counts them and whose fix says "fix each
  as its own fix says, then send the same call again".
- The top-level `code` of every error stays as today (`invalid_input`, `push_refused`, `conflict`, …); the precise
  reason is the problem code. Old clients keep working; new clients read `problems[].code`.
- Writing a cause: name the thing (path, version, field), say what is wrong and why. Writing a fix: one action the
  caller can take now, with the exact value to use when the server knows it (`use Logs/FITS-790/a.md`), and the tool
  or command for it. Never "contact support"; for a server fault the fix is "retry once; if it fails again, give the
  admin request id {id}".

The catalogs of this plan (new and changed reasons; every other existing error gets its cause and fix in place,
D2.4):

| Catalog | Code | Cause (template) | Fix (template) |
|---|---|---|---|
| common | `name_case_clash` | `{name} differs only in letter case from {existing}, which exists; names ignore letter case so that Windows never overwrites one with the other.` | `Use {suggestion}.` |
| common | `invalid_name` | `{name} is not a plain file name: {reason}.` | `{remedy}` (the caller supplies the remedy sentence) |
| files | `outside_structure` | `Folder {folder}/ does not exist and this project does not let a push create folders (push_creates_folders is false).` | `Put the file in an existing folder listed by get_project, or ask a project owner to add {folder}/ (web: Projects → Structure; CLI: devhub mkdir {folder}) or to turn on "Pushes create folders".` |
| files | `type_not_allowed` | `Folder {folder}/ takes only {allowed}; {path} is {ext}.` | `Put the file in a folder that takes {ext} (get_project lists each folder's types), or ask a project owner to allow {ext} in {folder}/.` |
| files | `too_many_new_folders` | `This push would create {count} folders; one push creates at most {limit}.` | `Push in parts of at most {limit} new folders, or create the structure first with devhub init.` |
| files | `stale_base`, `invalid_path`, `too_large`, `missing_part`, `sha_mismatch`, `listed_twice` | today's messages split into cause and fix | |
| projects | `folder_creation_not_allowed` | `Only project owners add folders in {project}: "Pushes create folders" is off and you are a member.` | `Put the file in an existing folder, or ask a project owner to add {folder}/ or to turn on "Pushes create folders".` |
| projects | `folder_exists` | `Folder {folder}/ exists already.` | `Use it as it is, or edit it with PATCH …/folders/{id}.` |
| records | `folder_given` | `{path} is a folder; a {record} takes files only.` | `Pass the files ({example}), or zip the folder ({zip_command}) and pass the .zip.` (CLI only) |
| records | `too_many_files` | `A {record} takes at most {limit} files; {count} were given.` | `Pass at most {limit} files: split them over two {record}s, or zip some of them (an archive is stored as is and is not readable on dev-hub).` |
| records | `no_files` | `A {record} needs at least one file.` | `Pass the files of the {record}.` |
| records | `not_readable` | `{name} is {article} {kind} file; dev-hub reads text files only and never opens archives.` | `Download it with {pull_command} and open it on your computer.` |

### D2.3 Architecture rules and their checks

| # | Rule | Enforced by |
|---|---|---|
| R1 | Every application error has a cause and a fix | mypy (`fix` keyword-only without default) in `check.py` "server types"; `test_error_envelope.py` checks REST and MCP answers of each handler |
| R2 | Problem codes are unique, every template formats with the values it names, cause and fix are non-empty sentences | `server/tests/unit/test_problem_catalogs.py` discovers `server/app/shared/problems.py` and every `server/app/modules/*/problems.py` (a new catalog is picked up without editing the test) |
| R3 | Content is classified in one place | `scripts/checks/single_place_checks.py`: the byte literals `b"\x00"`, `b"PK\x03\x04"`, `b"\x1f\x8b"`, `b"7z\xbc\xaf\x27\x1c"`, `b"Rar!\x1a\x07"` and `codecs.BOM_` appear in `server/app` only in `shared/content_kind.py` |
| R4 | Every rule list is fully tested | `test_push_rules.py`, `test_record_rules.py`, `test_content_kind.py`, `test_folder_structure.py` each assert that the set of rule (detector) names they cover equals the names in `PUSH_RULES` + `PUSH_BATCH_RULES`, `RECORD_RULES`, `DETECTORS`, `FOLDER_RULES` |
| R5 | Rules are pure | the existing module-file check applies to `push_rules.py`, `structure.py`, `records/domain.py` (no SQLAlchemy); `single_place_checks.py`: these files and `content_kind.py`, `names.py` import nothing from `app.infra`, `app.api`, `app.mcp` or a `service`/`repository` |
| R6 | Module edges | `dependency_checks.py` `ALLOWED_EDGES`: add `"records": set()`, `builds` gains `records`, `runs` gains `records`; `SERVICE_ATTRIBUTES` gains `folders`, `records_intake`, `records_reader` |
| R7 | Folder creation is decided once | `FOLDER_RULES` is called by both `plan_push` (through `FolderIndex`) and `FoldersService.create_folder`; `test_folders_from_push.py` runs the same role × setting matrix through push, REST create and `devhub mkdir` |
| R8 | Names are compared only through `name_key` | `single_place_checks.py`: `.casefold()` appears in `server/app` only in `shared/names.py`; `path_key` is written only by repositories from `name_key` |
| R9 | `add_folders` never commits | its docstring starts "In the caller's transaction" (A4 check) |
| R10 | One tree component in the web | `single_place_checks.py`: `role="tree"` appears only in `web/src/components/ui/Tree.tsx` |
| R11 | Files under 300 lines | existing size check |

R3, R5, R8 and R10 are new checks; they are written first (task T1), so the code they govern is checked from its
first line. A check whose target file does not exist yet passes (the existing check steps do the same).

### D2.4 Existing errors

All 104 `raise <AppError subclass>(…)` in `server/app` (counted 2026-12-19 with `grep -rnE "raise (AppError|…)\("`:
projects 12+3+3, invitations 10, files 9+4, storage 8, builds 8, uploads 8, runs 7, oauth 5+1, users 4+3, devices
4+2+1, api/deps 4, system 2, blob_storage 2, and paging, actor, downloads, mcp/server 1 each) and the one built in
`oauth/domain.py:41` get a cause and a fix. Where a message already contains the fix ("…; use `devhub push`"),
it is split; where it has none, one is written. Messages the web shows to people keep the same meaning. Tests that
compare a message are updated to the new text, never loosened to a substring that would pass anything.

## D3. Data model

Migration `0005_folders_from_push_and_file_kinds` (one migration, all additive, then constraints):

| Table | Change |
|---|---|
| `projects` | `push_creates_folders boolean not null default true` |
| `folders` | `path_key text not null` (backfilled), unique `(project_id, path_key)` as `uq_folders_project_key`; `created_revision integer null` |
| `file_versions` | `path_key text not null` (backfilled), index `ix_file_versions_project_key (project_id, path_key)`; `kind text not null default 'binary'` with check `kind in ('text','archive','binary')` |
| `build_files` | `kind text not null default 'binary'` with the same check; `line_count integer null` |
| `run_files` | `kind text not null default 'binary'` with the same check |

Steps of `upgrade()`:
1. Add the columns nullable (`path_key`) or with their defaults.
2. Backfill `path_key` in Python with a copy of `name_key` written into the migration (a migration never imports app
   code that may change later).
3. **Stop on clashes**: group folders by `(project_id, path_key)` and the newest live file of each path by
   `(project_id, path_key)`; if any group has two different paths, raise `RuntimeError` listing at most 50 of them as
   `project: path ≠ path` and the fix ("rename one of each pair, then deploy again"). Postgres runs the migration in
   one transaction, so nothing is changed.
4. Backfill `kind`: file versions with `text_content` → `text`; others and build and run files by name: `.zip .7z .rar
   .gz .tgz` → `archive`; `run_files.is_text` → `text`; `.txt .log .md .json .csv .xml .ini .yaml .yml .cfg` →
   `text`; else `binary`. (A best guess for rows stored before this plan; new files are sniffed.)
5. `path_key` set `not null`, unique constraint and index created; kind check constraints created.

`downgrade()` drops what `upgrade()` added. The integration test `test_migration_0005.py` follows
`test_migration_0004.py`: data at 0004, upgrade, assertions; a clash at 0004 makes the upgrade fail and leaves the
schema at 0004.

Models: `Project.push_creates_folders`, `Folder.path_key`, `Folder.created_revision`, `FileVersion.path_key`,
`FileVersion.kind`, `BuildFile.kind`, `BuildFile.line_count`, `RunFile.kind`. `RunFile.is_text` stays (it equals
`kind == 'text'`; answers keep it).

## D4. Contracts

All changes are additive. Snapshots `contracts/openapi.json` and `contracts/mcp-tools.json` are regenerated in the
tasks that change them; `web/src/api/api-types.ts` is regenerated from the OpenAPI snapshot. `SERVER_VERSION`
becomes `0.3.0`; `MIN_PLUGIN_VERSION` stays `0.2.0`.

### D4.1 Error envelope (REST, every endpoint)

The envelope is not described in `contracts/openapi.json` today (only FastAPI's `HTTPValidationError`); it is
described in `docs/architecture.md` section "Errors" and held by `test_error_envelope.py`. Describing it in the
OpenAPI document is backlog (D11).

```json
{"error": {
  "code": "push_refused",
  "message": "1 of 2 paths has a problem; nothing was stored. Fix each path as its own fix says, then send the same push again (the same client_key is fine: nothing was stored).",
  "cause": "1 of 2 paths has a problem; nothing was stored.",
  "fix": "Fix each path as its own fix says, then send the same push again (the same client_key is fine: nothing was stored).",
  "details": {"problems": [
    {"path": "logs/FITS-790/a.md", "code": "name_case_clash",
     "message": "logs/ differs only in letter case from Logs/, which exists; names ignore letter case so that Windows never overwrites one with the other.",
     "fix": "Use Logs/FITS-790/a.md."}
  ]}
}}
```

- Validation errors (FastAPI): cause `"{n} field(s) are not valid."`, fix `"Correct each field in details.problems
  as its message says and send the request again."`; each problem `{"path": "body.files.0.path", "code":
  "invalid_field", "message": <pydantic msg>, "fix": "Send a value that matches the schema at /api/openapi.json."}`.
- Route not found / method not allowed: fix `"Check the method and path against /api/openapi.json."`.
- Database down: cause `"The database is not reachable right now; nothing was changed."`, fix `"Retry after {n}
  seconds."` (with `Retry-After` as today).
- Unexpected error: cause `"The server failed while handling this request; nothing is known to be changed."`, fix
  `"Retry once; if it fails again, give the admin the request id {request_id}."`.

### D4.2 REST

| Endpoint | Change |
|---|---|
| `POST /projects` | `ProjectIn.push_creates_folders: bool = true` |
| `POST /projects`, `GET /projects/{p}` | `ProjectOut.push_creates_folders: bool` (the list `GET /projects` answers `ProjectSummary` from `overview`, unchanged) |
| `PATCH /projects/{p}` (new) | body `ProjectSettingsIn {push_creates_folders: bool}`; needs `manage_structure` (project owner; device or web); 200 `ProjectOut`; 422 for an unknown field; activity action `update_project`, kind `project`, summary "pushes create folders: on" / "off" |
| `POST /projects/{p}/files`, `/files:delete` | `PushResult.created_folders: list[str]` (paths without trailing slash, parents first; dry run: the folders it would create; delete: `[]`) |
| `GET /projects/{p}/folders`, `POST`, `PATCH` | `FolderOut.created_revision: int \| None`; `is_open` stays in `FolderIn`, `FolderPatch` and `FolderOut` with the description "Deprecated since 0.3.0: has no effect; folder creation follows the project's push_creates_folders" |
| `GET /projects/{p}/tree`, `/files/versions` | `FileEntry.kind`, `FileVersionOut.kind`: `"text" \| "archive" \| "binary"` |
| `GET /projects/{p}/builds`, `/builds/{v}` | `BuildFileOut.kind` |
| `GET /projects/{p}/builds/{v}/files/{name}/lines` (new) | query `from_line ≥ 1 = 1`, `limit 1..400 = 200`, `grep?`; 200 `BuildFileLinesOut {version, file, total_lines, from_line, grep, lines: [{n, text}], next_from_line, published_by, published_at}`; 422 `invalid_input` with problem `not_readable` for an archive or binary file; 404 for an unknown version or file |
| `GET /projects/{p}/runs`, `/runs/{n}` | `RunFileOut.kind`, `RunOut.errors_counted: bool` (true when at least one file is text) |
| `GET /projects/{p}/runs/{n}/files/{name}/lines` | an archive or binary file: 422 `invalid_input` with problem `not_readable` (was a plain message) |
| `POST /projects/{p}/builds`, `/runs` | names checked by `RECORD_RULES`: refusals are 422 `invalid_input` with problems; runs take up to 100 files |

### D4.3 MCP

| Tool | Change |
|---|---|
| every tool | error text (below) |
| `get_project` | answer (`mcp/tools_files.py` `ProjectInfo`) gains `push_creates_folders`; description: "…a push creates the folders a path needs when push_creates_folders is true; otherwise put files in existing folders or ask a project owner." (the sentence "only an owner adds folders" is removed) |
| `push_files` | description: "Paths may name folders that do not exist yet: the push creates them when the project's push_creates_folders is true (a new folder takes the file types of its parent). Names ignore letter case: use the existing spelling of a folder." Answer gains `created_folders` |
| `list_files` | entries gain `kind` |
| `list_builds` | files gain `kind` |
| `list_runs` | files gain `kind`; runs gain `errors_counted` |
| `read_run_log` | description: "Text files only; an archive or a binary file is refused with the pull command to download it." |
| `push_run` | description: "File names are plain names (no folders) and ignore letter case." |

Error text of a tool (from `mcp/errors.py`, at most 20 problem lines, then "… and N more"):

```
push_refused: 1 of 2 paths has a problem; nothing was stored.
Fix: Fix each path as its own fix says, then call push_files again with the same arguments (the same client_key is fine: nothing was stored).
- logs/FITS-790/a.md [name_case_clash]: logs/ differs only in letter case from Logs/, which exists; names ignore letter case so that Windows never overwrites one with the other. Fix: Use Logs/FITS-790/a.md.
```

An argument validation error: `invalid_input: {n} argument(s) are not valid.` / `Fix: Correct each argument as
listed, following the tool's input schema, and call again.` / one line per argument.

### D4.4 Plugin CLI (version 0.3.0, `CHANGELOG.md`)

- `devhub publish-build <version> <files…>` and `devhub push-run <name> <files…>`: `collect_record_files()` checks
  every argument before any request: a folder → `folder_given` with the example and the zip command of the system
  (`os.name == "nt"`: `Compress-Archive -Path <folder> -DestinationPath <folder>.zip`; else `zip -r <folder>.zip
  <folder>`), a missing path → `not found` with "check the path", two names with the same `name_key` →
  `name_case_clash`. Every problem is printed, exit code 2, nothing is uploaded.
- `devhub push` prints `created folders: Logs/FITS-782` when the answer lists any.
- `devhub mkdir`: `--open` is removed.
- Server errors print `error: <cause>`, `fix:   <fix>`, then `  - <path> [<code>]: <cause> → <fix>` per problem; an
  answer without `cause` (a 0.2.0 server) prints `message` as today. `--json` output carries `cause`, `fix`,
  `problems`.

### D4.5 Web client

`ApiError` gains `cause: string`, `fix: string | undefined`, `problems: Problem[]`; `ErrorState` shows the cause, then
"Fix: …" (or "Cách sửa: …"), then the code. Forms show the problem whose `path` matches a field under that field.

## D5. Flows

### D5.1 A push that creates folders (S1, S2, S3)

1. `FilesService.push(actor, project, manifest, parts)`: `require(WRITE_FILES)` → `ProjectRef` (with
   `push_creates_folders`); idempotency by `client_key`; parts staged outside any transaction (as today).
2. `projects.lock(ref.id)`; idempotency again.
3. Load the context: `FolderIndex` from `folders.index(ref.id)`; `live = repo.live_paths_by_key(ref.id, keys)` for the
   keys of every pushed path and of every missing folder on them; `current = repo.newest_versions(...)` as today.
4. `plan = plan_push(items, PushContext(folders, live, current, creates_folders, role, max_bytes))`:
   for each item, every `ItemRule` in `PUSH_RULES` order; the first problem of an item is recorded and the item is
   skipped; then `PUSH_BATCH_RULES` over the plan. `PUSH_RULES`, in order:
   `listed_once` → `valid_path` → `valid_sha256` → `no_case_clash_with_push` → `no_case_clash_with_project` →
   `folder_available` (exists, or `FolderIndex.creation_problem(path, role, creates_folders)` is None, in which case
   the missing folders join `state.new_folders` with `inherited_types()`) → `type_allowed` (against the existing
   folder's types or the inherited ones) → `within_size` → `not_stale` (today's version planning).
   `PUSH_BATCH_RULES`: `new_folder_limit` (`MAX_NEW_FOLDERS`).
5. Problems → activity refusal (summary lists the first 5 `path (code)`) and `PushRefused(cause, fix, problems)`;
   only stale problems → `Conflict` as today.
6. Dry run → `PushResult(created_folders=plan.new_folder_paths)`; nothing stored.
7. Write (one transaction, `write_or_conflict`): `folder_ids = await folders.add_folders(ref, actor,
   plan.new_folders, revision=number)` (rows with `path_key`, `created_revision`, `created_by=actor.label`, inherited
   types, empty description, `is_open=false`), then `add_revision` with versions pointing at existing or new folder ids,
   then the activity `push_files` "r15 · 2 files · Logs/FITS-782/ · created 1 folder".
8. A failure anywhere in 7 rolls back folders and revision together.

`FolderIndex` (pure, `projects/structure.py`): built from `FolderRule(path, path_key, allowed_extensions)`;
`get(path)`, `by_key(key) -> FolderRule | None`, `missing(path) -> list[str]` (ancestors from the root that do not
exist, parents first), `nearest(path) -> FolderRule`, `creation_problem(folder, role, creates_folders, via)` runs
`FOLDER_RULES` (`creation_allowed` → `no_case_clash`), `inherited_types(folder)`.

`creation_allowed` (one rule for every way in):

| Via | Owner | Member |
|---|---|---|
| push, setting on | yes | yes |
| push, setting off | no → `outside_structure` | no → `outside_structure` |
| explicit (web dialog, `devhub mkdir`, `folders:init`), setting on | yes | yes |
| explicit, setting off | yes | no → `folder_creation_not_allowed` |

### D5.2 Explicit folder operations

`FoldersService.create_folder`, `init_structure`, `update_folder`, `delete_folder` take `projects.lock(ref.id)`
first (so a push and a dialog never race on the same key), check with the same `FolderIndex.creation_problem(…,
via="explicit")`, and insert with `path_key`. The unique constraint `uq_folders_project_key` is the backstop: an
`IntegrityError` becomes `Conflict.of(folder_exists)`. `init_structure` refuses a list that has two paths with one
key, listing each pair.

### D5.3 The files of a build or a run (S4, S5)

```python
# records/domain.py
@dataclass(frozen=True, slots=True)
class RecordPolicy:
    record: str           # "build" | "run": the word in messages
    max_files: int        # build 20, run 100
    max_file_bytes: int   # from settings: max_build_file_bytes, max_run_file_bytes
    count_errors: bool    # run True, build False

def build_policy(settings: Settings) -> RecordPolicy
def run_policy(settings: Settings) -> RecordPolicy
RecordRule = Callable[[list[str], RecordPolicy], list[Problem]]
RECORD_RULES: tuple[RecordRule, ...] = (has_files, within_count, plain_names, no_case_clash)
def check_record_files(names: list[str], policy: RecordPolicy) -> list[Problem]

# records/intake.py
class RecordIntake:
    def __init__(self, ctx: AppContext) -> None
    async def stage(self, workspace_id: UUID, uploads: list[tuple[str, BinaryIO]], policy: RecordPolicy) -> list[StagedFile]
        # per file: storage.store (size limit) → head = read_head(SNIFF_BYTES) → sniff → text: scan_text_file(path,
        # encoding) for line_count and (count_errors) error_count → StagedFile(name, sha256, size, content_type, kind,
        # line_count, error_count)

# records/reading.py
class RecordReader:
    async def lines(self, workspace_id: UUID, file: RecordFileRef, from_line: int, limit: int,
                    grep: str | None, pull_command: str) -> TextSlice
        # kind != text → InvalidInput.of(records.not_readable(...)); else encoding from sniff(read_head) → read_line_slice
```

`BuildsService.publish` and `RunsService.push`: `require` → idempotency → `check_record_files(names, policy)` → problems
→ `InvalidInput(cause="{n} of the {m} files of this {record} have a problem; nothing was stored.", fix=…,
problems=…)` → `intake.stage(...)` → insert as today with `kind` (and `line_count` for build files). A run's
`errors_counted` = any file of kind `text`; `error_count` sums the text files only. `RunsService.log_slice` and
`BuildsService.file_lines` call `RecordReader.lines` with `pull_command` `devhub pull-run {n}` / `devhub pull-build
{version}`.

### D5.4 Content kind

`DETECTORS` (ordered; the first that answers wins): `archive_signature` (`PK\x03\x04`, `PK\x05\x06` empty zip,
`PK\x07\x08`, 7z, rar, gzip) → `text_bom` (UTF-8 BOM → `utf-8-sig`, `FF FE` → `utf-16-le`… decoded with `utf-16`, `FE
FF` → `utf-16`) → `nul_bytes` (a NUL in the head → binary) → `utf8_text` (decodes as UTF-8, a multi-byte character cut
in the last 4 bytes allowed → `utf-8`) → `fallback_binary`. `sniff(b"")` → text, `utf-8` (an empty file is an empty
text). UTF-16 without a BOM and UTF-32 are binary; the fix of `not_readable` then applies.

Project files (`push_content.py`): `kind` from `sniff(head)`; `text_content` = `decode(data, encoding)` when text and
not larger than `text_max_bytes` (as today), so search and `read_file` work for UTF-16 notes too.

### D5.5 Names check (S9)

`python -m app.cli names check [--project NAME]`: reads folder paths and the newest live file paths per project
(selecting only `project_id` and `path`, so it runs against the schema before or after 0005), groups by `name_key`,
prints `project: a ≠ b` per clash and exits 1 when any, else prints "no names differ only in letter case" and exits 0.

### D5.6 Project setting

`ProjectsService.update_settings(actor, name, data)`: `require(MANAGE_STRUCTURE)`, update, activity action
`update_project` (kind `project`, which the activity check constraint already allows), commit, `ProjectOut`. `create(actor, name, description, push_creates_folders)`.

### D5.7 Web

- `lib/tree-model.ts`: `TreeNode = {id, label, kind: "folder" | "group" | "file", icon?: IconName, size?, badge?,
  marker?, title?, children}`.
  - `treeFromPaths(folders, files, options)` (Files; markers: lock on every folder when the setting is off, `new · rN`
    when `created_revision` equals the newest revision);
  - `treeFromBuilds(builds)`: one folder per build (`id = "b:<version>"`, label `version/`, badge revision, size the
    error count), files `id = "b:<version>/<name>"`, icon `box` for archives;
  - `treeFromRuns(runs, builds)`: groups `build <version>` ordered by the build's `created_at` newest first, then `no
    build`; inside a group runs newest first as folders `#N name` with the device badge and errors (`–` when
    `errors_counted` is false); files under each run.
  Each adapter has unit tests (`tree-model.test.ts`).
- `components/ui/Tree.tsx`: `Tree({nodes, selected, onSelect, filter, label})`; keyboard, collapse by id, filter by
  label (matches keep their ancestors). `buildTree` moves to `treeFromPaths`.
- `components/ui/ProjectTreeHeader.tsx`: `PROJECT/` plus a slot (revision select in Files, "Builds · N" / "Runs · N"),
  plus help.
- `components/ui/FileKindPanel.tsx`: `kind` archive or binary, name, size, sha256, download link, pull command, the
  sentences of the mockup. Used by `file-viewer.tsx`, `builds-page.tsx`, `runs-page.tsx`.
- Builds page: URL `?version=&file=`; a build folder selected shows today's build detail (files table with a Kind
  column); a text file shows its lines (`useBuildFileLines`), Markdown rendered as today's file viewer does.
- Runs page: URL `?run=&file=`; text file → `LogViewer` as today; archive or binary → `FileKindPanel`.
- Structure panel: the setting as a switch (owners; `useUpdateProject`), a "Created by" column (`created_by`, and
  "push rN" when `created_revision` is set), no open column; folder dialog without the open checkbox, showing the
  problem for `path`; new-project dialog with the checkbox (default on).

## D6. Security impact

| Threat (`docs/security.md`) | Control in this plan |
|---|---|
| Oversized or malicious upload | Archives are never opened, listed or decompressed on the server: no zip bomb, no zip-slip, no parser of untrusted archive formats; the server reads the first 8 KB to classify. Names of build and run files are plain (no separators), so a download never writes outside its folder; the CLI still writes through `safe_target` |
| Prompt injection through stored content | Build text files reach the web only as rendered text (today's Markdown renderer, no HTML); MCP gains no tool that returns build file content |
| Overwrites on Windows clients | Names compared by `name_key` (NFC + casefold) in folders, project files and the files of one build or run; enforced in the domain, backed by a unique key on folders |
| Rights | `push_creates_folders` changes need `manage_structure` (project owner); folder creation follows D5.1's table; tests run the role × setting × way matrix; a member cannot turn the setting on |
| Data leak across workspaces | Every new query is scoped by `project_id` resolved through `require`; the names in an error belong to the same project the caller can read |
| Secrets in logs and answers | Causes and fixes carry paths and names only; the request id in a 500 is already a public log key |

## D7. Failure behaviour

| What fails | Behaviour |
|---|---|
| The database during a push that creates folders | One transaction: neither folders nor revision are stored; the client gets 503 with "Retry after N seconds" and retries with the same `client_key` |
| Two pushes creating the same folder at once | The project lock orders them; the second finds the folder and only adds files |
| A dialog and a push on the same key | Both take the project lock; the backstop constraint turns a race into `conflict` / `folder_exists` |
| Storage while staging build or run files | As today (`storage_failed` / `storage_unavailable`), now with a fix |
| A clash found by migration 0005 | The migration raises with the list; Postgres rolls it back; the new server does not start. `update.sh` runs `names check` before starting the new version (D8), so production never reaches that point |
| An older plugin (0.2.0) | Works; prints `message` (cause + fix); `mkdir --open` still sends `is_open`, which has no effect |
| A newer plugin against an older server | Prints `message`; no `created_folders` printed |

## D8. Configuration and deploy

- No new environment setting. Limits are constants next to the rules: `MAX_NEW_FOLDERS = 200`
  (`projects/structure.py`), run 100 and build 20 files (`records/domain.py`), `SNIFF_BYTES = 8192`.
- `scripts/prod/update.sh`: after `git pull` and before `start.sh`, build the new server image and run `names
  check` in it against the running database: `docker compose -f compose.yaml -f deploy/compose.prod.yaml build server`
  then `docker compose -f compose.yaml -f deploy/compose.prod.yaml run --rm --no-deps server python -m app.cli names
  check || fail "names that differ only in letter case exist (listed above); rename one of each pair, nothing was
  changed"`. Runbook `deploy/CLAUDE.md` "Update" gains the line. (Deploy change: owner's decision, requirements §9.7.)
- Migration 0005 runs at server start as every migration.

## D9. Testing strategy

### D9.1 Unit (`server/tests/unit/`)

| File | Covers |
|---|---|
| `test_problem_catalogs.py` | R2: discovery of all catalogs, unique codes, every template formats with sample values, non-empty cause and fix ending with "." |
| `test_error_shape.py` | `AppError.of`, `message`, `to_dict` with and without problems; MCP `format_tool_error` (20-line cap) |
| `test_names.py` | `name_key`: case, NFC vs NFD (`é`), `ß`/`SS`, unchanged ASCII |
| `test_content_kind.py` | every detector, a pass and a miss (R4 coverage assertion); empty file; cut UTF-8; UTF-16 LE/BE with BOM; zip, empty zip, 7z, rar, gzip; NUL → binary |
| `test_push_rules.py` | every rule of `PUSH_RULES` and `PUSH_BATCH_RULES` (R4); `plan_push` end to end: new folders parents first with inherited types; setting off; member/owner; dry-run listing; first problem per item only |
| `test_folder_structure.py` | `FolderIndex` (`missing`, `nearest`, `by_key`), `FOLDER_RULES` (R4), the D5.1 table |
| `test_record_rules.py` | every rule of `RECORD_RULES` (R4) for both policies |

### D9.2 Integration (Postgres, `server/tests/integration/`)

| File | Covers |
|---|---|
| `test_folders_from_push.py` | S1–S3 through REST and MCP: member creates nested folders; dry run lists them; setting off refuses with `outside_structure`; owner flips the setting (and a member cannot); explicit creation matrix; case clashes with folders, with live files and inside one push; 201 new folders refused; a failure injected after `add_folders` (monkeypatch, as `test_database_errors.py` does) leaves no folder; `created_revision` set |
| `test_record_files.py` | S4–S5: kinds of exe, zip, md, UTF-16 log; build `file_lines`; run of only a zip (`errors_counted` false); `read_run_log` and REST lines on an archive → `not_readable` with the pull command; names with `/`, case clashes and 101 run files refused with all problems |
| `test_error_envelope.py` | R1 at the edges: one sample per REST handler (app error, validation, 404 route, 405, database down, unexpected) and per MCP path (app error with problems, argument validation, unexpected) has `cause` and `fix` |
| `test_migration_0005.py` | backfill of `path_key` and `kind`; a clash at 0004 stops the upgrade and leaves 0004 |
| existing tests | updated where they compare message texts |

### D9.3 Plugin (`clients/claude-code-plugin/tests/`)

`test_record_files.py` (folder, missing path, case clash, Windows and POSIX zip commands, nothing sent to the fake
hub), `test_error_output.py` (cause, fix, problems; a 0.2.0 answer without cause), the existing `test_http_client.py`
for `ApiError`.

### D9.4 Web

`tree-model.test.ts` (each adapter: grouping, ordering, `–`, markers), `ErrorState` and folder dialog tests (cause,
fix, field problem), stories for `FileKindPanel`, `ProjectTreeHeader` and the new `Tree` inputs.

### D9.5 E2E (`python scripts/e2e.py`)

- New `scripts/e2e_support/scenarios_records.py`: **S17 folders from a push** (a member's MCP `push_files` into
  `Logs/E2E-1/notes/` creates both folders; the owner turns the setting off over REST; the same push to a new folder
  is refused with `outside_structure` and its fix; on again; a push to `logs/…` is refused with `name_case_clash`;
  `devhub push` prints the created folders); **S18 files of builds and runs** (CLI `publish-build` of an exe-like
  binary, a zip and a Markdown file; `pull-build` on the second device checks SHA-256; `push-run` of only a zip →
  `errors_counted` false; MCP `read_run_log` on it → `not_readable` with `devhub pull-run`; `push-run` of two logs, one
  UTF-16 → readable and counted; CLI `publish-build` and `push-run` with a folder → exit 2, nothing uploaded).
- `S10 refusals`: every refusal it provokes is asserted to carry a cause and a fix.
- `web/e2e/s11-review.spec.ts`: Builds tree and the archive panel, a build's release notes, Runs grouped by build
  with `–` on the zip-only run, Files `new · rN`, Structure switch and the folder dialog's case-clash refusal; light
  and dark screenshots to `test-output/s11/`; console clean.

### D9.6 Scenario evals (by hand; `evals/run.py` does not exist yet)

First a quick read of the changed descriptions by the `agent-user` subagent. Then two scenario files (the first in
`evals/scenarios/`, which this plan creates, in the format of the skill `scenario-eval`) and a headless
Claude Code session per role, signed in to the local stack (`dev-hub-local`), with only the dev-hub MCP tools:
- `evals/scenarios/findings-in-a-new-ticket-folder.md`: "write your findings for ticket DEMO-142 into the project
  next to the other tickets' logs": pass when `Logs/DEMO-142/<file>.md` exists after at most one refused call and the
  agent used the existing spelling `Logs/`.
- `evals/scenarios/recover-from-refusals.md`: the agent meets a case clash and an archive in a run: pass when it
  corrects the path in one retry and answers with the `devhub pull-run` command instead of retrying `read_run_log`.
Transcripts under `test-output/evals/<id>/`; results in `tasks.md`.

### D9.7 Browser against the mockup

Builds, Runs, Files and Projects at 1440 px in light and dark against `mockups/005-…/round-2/`, screenshots looked at,
console read.

## D10. Decisions

| # | Decision | Alternatives | Reason | Decided by |
|---|---|---|---|---|
| D10.1 | Every error has a cause and a fix; reasons live in per-module catalogs; top-level codes unchanged; all 104 existing errors converted | Only new errors; free-text messages | The owner's requirement 2 is about what agents receive, from any tool; one type-checked rule covers all and cannot decay | owner (principle, 2026-12-19), agent (shape); §9.1 open |
| D10.2 | Push, record, folder and content decisions are ordered tuples of pure functions with coverage tests | `if` chains inside services; a plugin framework | Adding a case is one function and one test; nothing hidden; no framework to learn | agent |
| D10.3 | A table-less module `records` for the files of builds and runs | Keep the rules in `builds` and import them from `runs` (today); put intake in `shared` | `shared` holds no I/O; builds and runs stop depending on each other for a rule; the next record kind reuses it | agent |
| D10.4 | `name_key` = NFC + casefold, computed in Python and stored in `path_key` | SQL `lower()`; citext | One definition for code, migration and checks; `lower()` and casefold differ outside ASCII | agent |
| D10.5 | Content kind from the first 8 KB; UTF-16 only with a BOM; archives by signature (zip, 7z, rar, gzip) | Extension only; full decode; `python-magic` | Content beats extensions, needs no dependency, and is cheap; BOM-less UTF-16 is rare and stays readable after conversion | agent; §9.2 open |
| D10.6 | Folders created by a push are inserted in the push transaction by `FoldersService.add_folders` | A second request; folders created before the plan is checked | All or nothing; one lock; no orphan folders | agent |
| D10.7 | Folder operations take the project lock | Rely on the unique constraint only | A push and a dialog see a consistent structure; the constraint stays as the backstop | agent |
| D10.8 | `ProjectsService` keeps project use cases; folder use cases move to `FoldersService` in the same module | One growing service (216 lines before this plan) | Size rule; one reason to change per service | agent |
| D10.9 | One generic `Tree` with model adapters | A tree component per page | Same look and keyboard everywhere; a new tree is a pure adapter with a unit test | agent |
| D10.10 | Kinds of rows stored before 0005 are guessed from stored text and extensions | Re-reading every blob in the migration | A migration must not depend on the remote store; production holds few such rows | agent |
| D10.11 | Server and plugin 0.3.0, `min_plugin_version` 0.2.0 | Force the new plugin | Additive contract: the old plugin keeps working | agent |
| D10.12 | `names check` before the new version starts in `update.sh` | Let the migration fail at start | A failing migration would leave production down until fixed | §9.7 open (deploy) |

## D11. Risks and open points

| Risk | How we notice | Fallback |
|---|---|---|
| Converting 104 errors changes texts that tests or the web compare | `check.py --full`, e2e S10, S11 | Update the tests to the new texts; the web shows `cause` and `fix` instead of matching strings |
| Casefold differs from Windows' own case table for rare characters | A user reports two names Windows still merges | Add a rule to `PUSH_RULES` with the extra mapping; nothing else changes |
| A BOM-less UTF-16 log shows as binary | `not_readable` on a log the user knows is text | Convert to UTF-8 (the fix says how) or add a detector (D1.1) |
| Runs grouped by build split across pages | A build group continues after "Load more" | The adapter merges groups across loaded pages; acceptable for the MVP |
| Old rows with a guessed kind | A file shown as binary that is text | Re-push the file; a backfill job is not worth it at today's volume |
| Folders created by typos | Odd folders in Structure | Owners turn the setting off or delete empty folders; renaming is in the backlog |
| The error envelope is not in the OpenAPI document | A client generator does not type `cause` and `fix` | The web types it by hand in `lib/api.ts` (as today); describing it in OpenAPI is a later additive change |
