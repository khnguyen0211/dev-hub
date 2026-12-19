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
| `server/app/modules/projects/structure.py` | new, pure | `FolderRule` (moved from `files/domain.py`), `FolderIndex`, `FolderCreation` context, `FOLDER_RULES`, `folder_creation_problem()`, `inherited_types()`, `MAX_NEW_FOLDERS = 200`, the `LiveFileLookup` type |
| `server/app/modules/projects/problems.py` | new | catalog `projects` |
| `server/app/modules/projects/folders_service.py` | new | `FoldersService(session, projects, activity, live_files: LiveFileLookup)`: `folders`, `folder_rows`, `index` (a `FolderIndex`), `create_folder`, `init_structure`, `update_folder`, `delete_folder` (moved from `ProjectsService`), `add_folders` (in the caller's transaction), `created_in_revision(project_id, number) -> list[str]`. `LiveFileLookup = Callable[[UUID, list[str]], Awaitable[dict[str, str]]]` (key → spelling of the live file with that key), defined in `structure.py`, injected by `services.py` from `FilesService.live_paths_by_key`: `projects` never imports `files` (the edge `files → projects` exists; the reverse would be a cycle), the pattern of `FilesService.build_revision` |
| `server/app/modules/projects/service.py` | changed | project use cases only: `create` (with `push_creates_folders`), `update_settings`, `require`, `lock`, `get`, `list_visible`, `delete_project`; returns `ProjectRef` with `push_creates_folders` |
| `server/app/modules/projects/models.py`, `repository.py`, `schemas.py` | changed | D3, D4 |
| `server/app/modules/files/push_rules.py` | new, pure | `PushItem`, `PushContext`, `PushState`, `ItemRule`, `PUSH_RULES`, `BatchRule`, `PUSH_BATCH_RULES` |
| `server/app/modules/files/domain.py` | changed, pure | `plan_push(items, ctx) -> PushPlan` (runs the rules, plans versions and new folders); `PushPlan.new_folders` |
| `server/app/modules/files/push_content.py` | new | checks each staged part against the manifest and turns it into `StoredContent` with `kind` (moved out of `service.py`, which is at 268 lines) |
| `server/app/modules/files/problems.py` | new | catalog `files` |
| `server/app/modules/files/service.py`, `reads.py`, `repository.py`, `models.py`, `schemas.py` | changed | push uses the rules, the folder creation and `push_content`; `FilesService.live_paths_by_key(project_id, keys) -> dict[str, str]` (repository: the newest version of each path whose `path_key` is in `keys`, kept when its `sha256` is not null, answered as key → path); `kind`, `path_key` |
| `server/app/modules/records/` | new module, no tables | `domain.py` (`RecordPolicy`, `build_policy()`, `run_policy()`, `RECORD_RULES`, `check_record_files()`), `problems.py` (catalog `records`), `intake.py` (`RecordIntake.stage()`), `reading.py` (`RecordReader.lines()`), `schemas.py` (`StagedFile`, `RecordFileRef`, `TextSlice`) |
| `server/app/modules/builds/*` | changed | uses `records`; `kind`, `line_count` on build files; `file_lines()` for FR-9 |
| `server/app/modules/runs/*` | changed | uses `records`; `kind` on run files; `errors_counted`; no import of `builds.service` constants |
| `server/app/api/errors.py` | changed | envelope `{code, message, cause, fix, details}` for every handler (D4.1) |
| `server/app/api/uploads.py` | changed | its errors get cause and fix |
| `server/app/api/routes/projects.py`, `files.py`, `builds_runs.py` | changed | `PATCH /projects/{p}`, folder routes call `services.folders`, build file lines route |
| `server/app/mcp/errors.py` | new | `format_tool_error(exc) -> str` (D4.3), used by `tool_errors` |
| `server/app/mcp/server.py`, `tools_files.py`, `tools_runs.py`, `presenters.py` | changed | `INSTRUCTIONS` (D4.3), descriptions, `push_creates_folders`, `created_folders`, `kind`, `errors_counted` |
| `server/app/contracts.py` | changed | `contracts/mcp-tools.json` becomes `{"instructions": INSTRUCTIONS, "tools": [...]}`, so the server's instructions are checked like the tools |
| `server/app/services.py` | changed | `folders` (with the `live_files` lookup: `lambda project_id, keys: self.files.live_paths_by_key(project_id, keys)`), `records_intake`, `records_reader` properties; `FilesService` gets `self.folders` |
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

`message` stays a read-only property because `mcp/oauth_provider.py` (lines 93, 113, 116, 148, 174) passes
`exc.message` as the OAuth `error_description`, and `api/uploads.py:78` reads the `message` of Starlette's
`MultiPartException` (a different class, unchanged). `details` keeps its other keys (`limit`, `reason`, …);
`to_dict` adds `details["problems"]` only when there are problems.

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
| common | `name_kind_clash` | `{name} is taken: {existing} exists as a {existing_kind} at the same place, and a folder and a file cannot share a name (Windows and macOS refuse it on pull).` | `{remedy}` (file pushed where a folder is: `Put the file inside {existing}/ or give it another name.`; folder where a file is: `Give the folder another name; {existing} stays a file.`) |
| common | `invalid_name` | `{name} is not a plain file name: {reason}.` | `{remedy}` (the caller supplies the remedy sentence) |
| files | `outside_structure` | `Folder {folder}/ does not exist and this project does not let a push create folders (push_creates_folders is false).` | `Put the file in an existing folder listed by get_project, or ask a project owner to add {folder}/ (web: Projects → Structure; CLI: devhub mkdir {folder}) or to turn on "Pushes create folders".` |
| files | `type_not_allowed` | `Folder {folder}/ takes only {allowed}; {path} is {ext}.` | `Put the file in a folder that takes {ext} (get_project lists each folder's types), or ask a project owner to allow {ext} in {folder}/.` |
| files | `stale_base`, `invalid_path`, `too_large`, `missing_part`, `sha_mismatch`, `invalid_sha256` (Changed: `listed_twice` moved to `COMMON`, tasks I25) | today's messages split into cause and fix | |
| projects | `folder_creation_not_allowed` | `Only project owners add folders in {project}: "Pushes create folders" is off and you are a member.` | `Use an existing folder (get_project lists them), or ask a project owner to add {folder}/ or to turn on "Pushes create folders".` |
| projects | `too_many_new_folders` | `This {action} would create {count} folders; one push or one folder creation makes at most {limit}.` | `Send it in parts of at most {limit} new folders, or create the structure first with devhub init.` |
| projects | `folder_exists` | `Folder {folder}/ exists already.` | `Use it as it is, or edit it with PATCH …/folders/{id}.` |
| records | `folder_given` | `{path} is a folder; a {record} takes files only.` | `Pass the files ({example}), or zip the folder ({zip_command}) and pass the .zip.` (CLI only) |
| records | `too_many_files` | `A {record} takes at most {limit} files; {count} were given.` | `Pass at most {limit} files: split them over two {record}s, or zip some of them (an archive is stored as is and is not readable on dev-hub).` |
| records | `no_files` | `A {record} needs at least one file.` | `Pass the files of the {record}.` |
| common | `listed_twice` (Changed: tasks I25) | `{name} is listed twice in the same {call}.` | `List each {item} once.` |
| records | `not_readable` | `{name} is {article} {kind} file; dev-hub reads text files only and never opens archives.` | `Download it with {pull_command} and open it on your computer.` |

Two problem codes of a push become precise: "listed twice in the same push" and "sha256 must be 64 lowercase hex
characters" answer `invalid_path` today and answer `listed_twice` and `invalid_sha256` from 0.3.0. Problem codes
become a contract only with ADR 0014, no client reads these two (web, plugin and the MCP text checked 2026-12-19),
and `server/tests/unit/test_domain.py::test_plan_lists_every_problem` (which expects `invalid_path` for the path
listed twice today) is updated to `listed_twice`, with its `outside_structure` case run with the setting off.

`name_case_clash` names the first segment that clashes (`logs/` against `Logs/`), and `{suggestion}` is the whole
path rewritten with the existing spelling of every segment the server knows (`Logs/FITS-790/a.md`). When a push
has two of its own items that clash (no existing spelling), `{existing}` is the item listed first and the
suggestion uses its spelling.

**Error class and status of each new refusal** (every refusal carries cause, fix and its problem codes; the class
decides the top-level code and status, which do not change for existing refusals):

| Where | Problem codes | Raised as |
|---|---|---|
| A push (`POST …/files`, MCP `push_files`) | `outside_structure`, `type_not_allowed`, `too_many_new_folders`, `name_case_clash`, `name_kind_clash`, `invalid_path`, `invalid_sha256`, `too_large`, `missing_part`, `sha_mismatch`, `listed_twice` | `PushRefused` 422 with `problems` (one per path) |
| A push whose only problems are stale | `stale_base` | `Conflict` 409 with `problems` (as today) |
| Explicit folder creation (`POST …/folders`, `folders:init`) | `folder_creation_not_allowed` | `Forbidden` 403 (as today's member refusal) |
| Explicit folder creation | `folder_exists`, `name_case_clash`, `name_kind_clash` | `Conflict` 409 (as today's "exists already"), via `Conflict.of(...)`; `folders:init` with several: `Conflict(cause, fix, problems)` |
| Explicit folder creation | `too_many_new_folders`, `invalid_path` | `InvalidInput` 422 |
| Project setting (`PATCH /projects/{p}`) by a member | the existing `require` refusal | `Forbidden` 403 |
| Files of a build or run (`POST …/builds`, `…/runs`, MCP `push_run`) | `no_files` (builds only, tasks I24), `too_many_files`, `invalid_name`, `name_case_clash`, `listed_twice` | `InvalidInput` 422 with `problems` (one per file) |
| Lines of a build or run file | `not_readable` | `InvalidInput` 422 via `InvalidInput.of(...)` |

The web folder dialog and an agent's push therefore show the same cause and fix for one clash (S3) with different
statuses (409, 422): clients read `problems[].code`, never the status, to tell reasons apart.

### D2.3 Architecture rules and their checks

| # | Rule | Enforced by |
|---|---|---|
| R1 | Every application error has a cause and a fix | mypy (`fix` keyword-only without default) in `check.py` "server types"; `test_error_envelope.py` checks REST and MCP answers of each handler |
| R2 | Problem codes are unique, every template formats with the values it names, cause and fix are non-empty sentences | `server/tests/unit/test_problem_catalogs.py` discovers `server/app/shared/problems.py` and every `server/app/modules/*/problems.py` (a new catalog is picked up without editing the test) |
| R3 | Content is classified in one place | `scripts/checks/single_place_checks.py`: the byte literals `b"\x00"`, `b"PK\x03\x04"`, `b"\x1f\x8b"`, `b"7z\xbc\xaf\x27\x1c"`, `b"Rar!\x1a\x07"`, the BOM bytes (`b"\xef\xbb\xbf"`, `b"\xff\xfe"`, `b"\xfe\xff"`) and `codecs.BOM_` appear in `server/app` only in `shared/content_kind.py` |
| R4 | Every rule list is fully tested | `test_push_rules.py`, `test_record_rules.py`, `test_content_kind.py`, `test_folder_structure.py` each assert that the set of rule (detector) names they cover equals the names in `PUSH_RULES` + `PUSH_BATCH_RULES`, `RECORD_RULES`, `DETECTORS`, `FOLDER_RULES` |
| R5 | Rules are pure | the existing module-file check applies to `push_rules.py`, `structure.py`, `records/domain.py` (no SQLAlchemy); `single_place_checks.py`: these files and `content_kind.py`, `names.py` import nothing from `app.infra`, `app.api`, `app.mcp` or a `service`/`repository` |
| R6 | Module edges | `dependency_checks.py` `ALLOWED_EDGES`: add `"records": set()`, `builds` gains `records`, `runs` gains `records`; `SERVICE_ATTRIBUTES` gains `folders`, `records_intake`, `records_reader` |
| R7 | Folder creation is decided once | `FOLDER_RULES` is called by both `plan_push` (through `FolderIndex`) and `FoldersService.create_folder` / `init_structure`; `test_folders_from_push.py` runs the role × setting matrix through push and `test_folders_explicit.py` through REST `POST …/folders` (`devhub mkdir` and the web dialog call that route; e2e S17 covers `devhub mkdir`). Changed: split in two files by the size rule (tasks I17) |
| R8 | Names are compared only through `name_key` | `single_place_checks.py`: `.casefold()` appears in `server/app` only in `shared/names.py` (the copy inside migration 0005 is outside `server/app`, on purpose: a migration never imports app code); `path_key` is written only by repositories from `name_key` |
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
3. **Stop on clashes**: put every folder (except the root `''`) and the newest live version of every file path in
   one list per project, each as `(path_key, path, kind)` with kind `folder` or `file`; group by `path_key`; a group
   with two entries that differ in `path` or in kind is a clash. Raise `RuntimeError` listing at most 50 clashes as
   `project: path (folder) ≠ path (file)` and the fix ("rename one of each pair on the web or with devhub, then deploy
   again"). Postgres runs the migration in one transaction, so nothing is changed. The rule is the same function as
   `names check` (D5.5) but a copy inside the migration file.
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
becomes `0.3.0`; `MIN_PLUGIN_VERSION` stays `0.2.0`. `server/pyproject.toml`, `web/package.json` and the image tags in
`compose.yaml` carry the same number (D8, D10.23).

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

- Validation errors (FastAPI, and the JSON field of a multipart upload in `api/uploads.py`): cause `"{n} field(s)
  are not valid."`, fix `"Correct each field in details.problems as its message says and send the request again."`;
  each problem `{"path": "body.files.0.path", "where": "body.files.0.path", "code": "invalid_field", "message":
  <pydantic msg>, "fix": "Send a value that matches the schema at /api/openapi.json."}`. `where` is today's field
  and stays with the same value (contracts are additive); new clients read `path`.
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
| `PATCH /projects/{p}` (new) | body `ProjectSettingsIn {push_creates_folders: bool}` (`model_config = ConfigDict(extra="forbid")`, so an unknown field is 422); needs `manage_structure` (project owner; device or web); 200 `ProjectOut`; activity action `update_project`, kind `project`, summary "pushes create folders: on" / "off"; the same value again is 200 and records nothing |
| `GET /api/v1/meta` (public, as today) | The answer becomes the model `MetaOut {server_version: str, min_plugin_version: str, mcp_path: str, commit: str \| None}` (was an untyped `dict[str, str]`; the three fields keep their values). `commit`: the short git commit (7 to 40 lowercase hex characters) the server image was built from, `null` when the image was built without one (a plain `docker compose build`, tests); description "The git commit this server was built from; null when unknown." (FR-16, D10.21) |
| `POST /projects/{p}/files`, `/files:delete` | `PushResult.created_folders: list[str] = []` (paths without trailing slash, parents first; dry run: the folders it would create; a retry with a stored `client_key`: the folders whose `created_revision` is that revision; delete: `[]`) |
| `GET /projects/{p}/folders`, `POST`, `PATCH` | `FolderOut.created_revision: int \| None` (null for folders made explicitly or before 0.3.0); `is_open` stays in `FolderIn`, `FolderPatch` and `FolderOut` with the description "Deprecated since 0.3.0: has no effect; folder creation follows the project's push_creates_folders" (it is still stored as given, `false` for folders made by a push) |
| `POST /projects/{p}/folders`, `folders:init` | missing parent folders are created in the same request (FR-4, D5.2); the answer is unchanged (`POST`: the named folder; `init`: every folder) |
| `GET /projects/{p}/tree`, `/files/versions` | `FileEntry.kind`, `FileVersionOut.kind`: `"text" \| "archive" \| "binary"` |
| `GET /projects/{p}/builds`, `/builds/{v}` | `BuildFileOut.kind` |
| `GET /projects/{p}/builds/{v}/files/{name}/lines` (new) | query `from ≥ 1 = 1` (the name of the runs' lines endpoint; the answer says `from_line`, tasks I23), `limit 1..400 = 200`, `grep?`; 200 `BuildFileLinesOut {version, file, total_lines, from_line, grep, lines: [{n, text}], next_from_line, published_by, published_at}`; 422 `invalid_input` with problem `not_readable` for an archive or binary file; 404 for an unknown version or file |
| `GET /projects/{p}/runs`, `/runs/{n}` | `RunFileOut.kind`, `RunOut.errors_counted: bool` (true when at least one file is text) |
| `GET /projects/{p}/runs/{n}/files/{name}/lines` | an archive or binary file: 422 `invalid_input` with problem `not_readable` (was a plain message) |
| `POST /projects/{p}/builds`, `/runs` | names checked by `RECORD_RULES`: refusals are 422 `invalid_input` with problems; runs take up to 100 files |

### D4.3 MCP

| Tool | Change |
|---|---|
| every tool | error text (below) |
| server `INSTRUCTIONS` (`mcp/server.py`, sent at `initialize`; now in the snapshot) | the sentence "A project is a folder whose structure only its owners change." becomes "A project is a folder tree whose folders its owners describe; a push creates the folders a path needs when the project's push_creates_folders is true. Names ignore letter case: reuse the spelling get_project shows. Every error states its cause and a Fix: line: do what the fix says, then retry once." The rest of the text stays |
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

- `devhub publish-build <version> <files…>` and `devhub push-run <name> <files…>`: `collect_record_files(paths,
  record, os_name) -> tuple[list[Path], list[CliProblem]]` checks every argument before any request. Problems (the
  plugin keeps its own texts; it does not import the server's catalogs):

  | Code | Cause | Fix |
  |---|---|---|
  | `folder_given` | `{path} is a folder; a {record} takes files only.` | `Pass the files ({example}), or zip the folder ({zip_command}) and pass the .zip.` with `{example}` = the first two files of the folder (`out/Release/Setup.exe out/Release/notes.md`) and `{zip_command}` for `os.name == "nt"`: `Compress-Archive -Path <folder> -DestinationPath <folder>.zip`, else `zip -r <folder>.zip <folder>` |
  | `path_not_found` | `{path} does not exist.` | `Check the path (it is relative to {cwd}).` |
  | `name_case_clash` | `{name} and {other} differ only in letter case; dev-hub treats them as one name.` | `Rename one of them, or pass only one.` |

  The CLI compares names with its own `name_key` (NFC + casefold, a copy of the server's three lines in
  `record_files.py`). Every problem is printed, exit code 2, nothing is uploaded.
- `devhub push` prints `created folders: Logs/FITS-782, Logs/FITS-782/captures` when the answer lists any (a
  0.2.0 server sends none: nothing printed).
- `devhub mkdir <path>`: `--open` is removed (argparse then refuses `--open` with exit 2: only the owner used it);
  a nested path creates its missing parents on a 0.3.0 server (FR-4); the output stays `Created folder <path>/ in
  <project>.`.
- Server errors print `error: <cause>`, `fix:   <fix>`, then `  - <path> [<code>]: <cause> → <fix>` per problem; an
  answer without `cause` (a 0.2.0 server) prints `message` as today. `--json` output carries `cause`, `fix`,
  `problems`.
- `devhub status` prints `Server <url> (version 0.3.0, commit c650089) as …`; an answer without `commit` (or `null`)
  prints the version alone, as today; `--json` gains `server_commit` (`null` when unknown) (FR-16).
- Release: plugin 0.3.0 reached users with the early deploy of 2026-12-19, so plugin changes made after it (this
  `status` line, the skill's run limit of T9) ship as **0.3.1** with one `CHANGELOG.md` entry (D10.24).

### D4.5 Web client

`ApiError` gains `cause: string`, `fix: string | undefined`, `problems: Problem[]`; `ErrorState` shows the cause, then
"Fix: …" (or "Cách sửa: …"), then the code. Forms show the problem whose `path` matches a field under that field.

The rail (`components/layout/Rail.tsx`) and the sign-in frame (`features/auth/sign-in-frame.tsx`) show
`formatServerVersion(meta)` from `web/src/lib/server-version.ts`: `0.3.0 · c650089`, the version alone when `commit` is
`null` or absent (a 0.2.0 server), nothing while `meta` loads; the element's `title` says "Server 0.3.0, commit
c650089". One function, one unit test of the three cases (FR-16).

## D5. Flows

### D5.1 A push that creates folders (S1, S2, S3)

1. `FilesService.push(actor, project, manifest, parts)`: `require(WRITE_FILES)` → `ProjectRef` (with
   `push_creates_folders`); idempotency by `client_key` (a stored revision answers `_stored_result`, which now adds
   `created_folders = await folders.created_in_revision(ref.id, revision.number)`); parts staged outside any
   transaction (as today).
2. `projects.lock(ref.id)`; idempotency again.
3. Load the context: `FolderIndex` from `folders.index(ref.id)`; `live = repo.live_paths_by_key(ref.id, keys)` where
   `keys` = `name_key` of every pushed path and of every ancestor folder path of each (root excluded), computed
   before planning; `current = repo.newest_versions(...)` as today.
4. `plan = plan_push(items, PushContext(folders, live, current, creates_folders, role, max_bytes))`:
   for each item, every `ItemRule` in `PUSH_RULES` order; the first problem of an item is recorded and the item is
   skipped; then `PUSH_BATCH_RULES` over the plan. `PUSH_RULES`, in order:
   `listed_once` (`listed_twice`) → `valid_path` (`invalid_path`) → `valid_sha256` (`invalid_sha256`) →
   `no_case_clash_with_push` (any segment of this item and of an earlier item with one key and two spellings:
   `name_case_clash`; the path of one item equal by key to a folder on the path of another, in either order:
   `name_kind_clash`) →
   `file_name_free` (the file's own key: a live file with another spelling → `name_case_clash`; an existing folder →
   `name_kind_clash`) → `folder_available` (the parent folder exists with this exact spelling, or
   `FolderIndex.creation_problem(parent, role, creates_folders, via="push", live)` is None, in which case the missing
   folders join `state.new_folders` with `inherited_types()`; the folder rules report a segment spelled differently
   from an existing folder as `name_case_clash` and a missing folder whose key is a live file as `name_kind_clash`)
   → `type_allowed` (against the existing folder's types or the inherited ones) → `within_size` → `not_stale`
   (today's version planning). So every clash of a folder is found by `FOLDER_RULES`, for a push and for explicit
   creation alike (R7), and the push rules check only the file itself and the push's own items.
   `PUSH_BATCH_RULES`: `new_folder_limit` (`MAX_NEW_FOLDERS`). A folder planned by an earlier item counts as
   existing for the later items (`PushState` keeps it in a copy of the index), so two files of one new folder create
   it once. A deleted file (newest version a tombstone) is not live: its name is free for a folder, and its own path
   may be pushed again as today.
5. Problems → activity refusal (summary lists the first 5 `path (code)`) and `PushRefused(cause, fix, problems)`;
   only stale problems → `Conflict` as today.
6. Dry run → `PushResult(created_folders=plan.new_folder_paths)`; nothing stored.
7. Write (one transaction, `write_or_conflict`): `folder_ids = await folders.add_folders(ref, actor,
   plan.new_folders, revision=number)` (rows with `path_key`, `created_revision`, `created_by=actor.label`, inherited
   types, empty description, `is_open=false`), then `add_revision` with versions pointing at existing or new folder ids,
   then the activity `push_files` "r15 · 2 files · Logs/FITS-782/ · created 1 folder".
8. A failure anywhere in 7 rolls back folders and revision together.

`FolderIndex` (pure, `projects/structure.py`): built from `FolderRule(path, path_key, allowed_extensions)`;
`get(path)`, `by_key(key) -> FolderRule | None`, `missing(path) -> list[str]` (the folder and its ancestors that do
not exist with this exact spelling, parents first, root excluded; a segment that exists only in another spelling is
listed, and `no_case_clash` then refuses it), `nearest(path) -> FolderRule`, `creation_problem(folder, role,
creates_folders, via, live_files) -> Problem | None` runs `FOLDER_RULES` (`no_case_clash` against folders →
`no_kind_clash` against `live_files: dict[str, str]`, the key → path answer of the lookup → `creation_allowed`) on
each missing folder, parents first, and returns the first problem. The clash rules come first so that a misspelt
`logs/` is answered "use `Logs/…`" even when the setting is off, which is the fix the caller needs.
`inherited_types(folder)` gives the allowed types of the nearest existing ancestor. `via` is `"push"` or
`"explicit"`.

`creation_allowed` (one rule for every way in):

| Via | Owner | Member |
|---|---|---|
| push, setting on | yes | yes |
| push, setting off | no → `outside_structure` | no → `outside_structure` |
| explicit (web dialog, `devhub mkdir`, REST `POST …/folders`), setting on | yes | yes |
| explicit, setting off | yes | no → `folder_creation_not_allowed` |

`folders:init` (the whole structure of a project that has none, used by `devhub init` right after creating the
project) stays owner-only through `require(MANAGE_STRUCTURE)`, as today; it runs the clash rules only.

### D5.2 Explicit folder operations

`FoldersService.create_folder`, `init_structure`, `update_folder`, `delete_folder` take `projects.lock(ref.id)`
first (so a push and a dialog never race on the same key) and insert with `path_key`.

`create_folder(actor, name, data)`:
1. `require(READ)`, `normalize_folder_path` (an invalid path: `InvalidInput`), lock.
2. The folder exists with this exact spelling → `Conflict.of(folder_exists)` (as today).
3. `missing = index.missing(path)`; `live = await live_files(ref.id, [name_key(p) for p in missing])`;
   `problem = index.creation_problem(path, role, creates_folders, via="explicit", live)`; a problem → activity
   refusal (summary `"{path}/: {code}"`) and the class of D2.2's table.
4. `len(missing) > MAX_NEW_FOLDERS` → `InvalidInput.of(too_many_new_folders)`.
5. Insert the missing parents (inherited types, empty description, `created_by` the caller, `created_revision`
   null), then the named folder (the description and types given; empty types mean every type, as today); one
   activity `create_folder` "Logs/FITS-782/ (with 1 parent)"; commit. The answer is the named folder.

This replaces today's "Create {parent}/ first; folders are created one level at a time." The web dialog's
"with sub-folders" loop (`structure-panel.tsx`, one `POST` per folder, parents first) keeps working unchanged.

`init_structure` refuses, before inserting anything, a list in which two paths share a key with two spellings
(`Conflict` with one `name_case_clash` problem per pair) and a path whose key is a live file (`name_kind_clash`);
it creates missing parents as today. The unique constraint `uq_folders_project_key` is the backstop for every
insert: an `IntegrityError` becomes `Conflict.of(folder_exists)`.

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
        # Called with no transaction open (the caller rolls back first, as runs do today: plan 002).
        # per file: blob = storage.store(workspace_id, source, policy.max_file_bytes) → head =
        # storage.read_head(workspace_id, blob.sha256, SNIFF_BYTES) → sniffed = sniff(head) → when text:
        # scan_text_file(await storage.local_path(workspace_id, blob.sha256), sniffed.encoding) for line_count and
        # error_count (error_count is 0 when not policy.count_errors) → StagedFile(name, sha256, size, content_type
        # (mimetypes, else text/plain or application/octet-stream as today), kind, line_count, error_count)

# records/reading.py
class RecordReader:
    async def lines(self, workspace_id: UUID, file: RecordFileRef, from_line: int, limit: int,
                    grep: str | None, pull_command: str) -> TextSlice
        # kind != text → InvalidInput.of(records.not_readable(...)); else encoding from sniff(read_head) → read_line_slice
```

`BuildsService.publish` and `RunsService.push` (and so `RunsService.push_text`, MCP `push_run`, which calls `push`):
`require` → idempotency → `check_record_files(names, policy)` → problems
→ `InvalidInput(cause="{n} of the {m} files of this {record} have a problem; nothing was stored.", fix=…,
problems=…)` → `intake.stage(...)` → insert as today with `kind` (and `line_count` for build files). A run's
`errors_counted` = any file of kind `text`; `error_count` sums the text files only. `RunsService.log_slice` and
`BuildsService.file_lines` call `RecordReader.lines` with `pull_command` `devhub pull-run {n}` / `devhub pull-build
{version}`.

### D5.4 Content kind

`DETECTORS` (ordered; the first that answers wins; each is `Callable[[bytes], Sniffed | None]`):
1. `archive_signature`: head starts with `PK\x03\x04`, `PK\x05\x06` (empty zip), `PK\x07\x08`, `7z\xbc\xaf\x27\x1c`,
   `Rar!\x1a\x07`, or `\x1f\x8b` (gzip) → `archive`.
2. `utf32_bom`: `FF FE 00 00` or `00 00 FE FF` → `binary` (checked before UTF-16, whose BOM `FF FE` is its prefix).
3. `text_bom`: `EF BB BF` → `text`, `utf-8-sig`; `FF FE` or `FE FF` → `text`, `utf-16` (Python's `utf-16` codec reads
   the BOM, picks the byte order and drops the BOM).
4. `nul_bytes`: a NUL in the head → `binary`.
5. `utf8_text`: the head decodes as UTF-8, a multi-byte character cut in its last 4 bytes allowed (today's rule) →
   `text`, `utf-8`.
6. `fallback_binary` → `binary`.

`sniff(b"")` → text, `utf-8` (an empty file is an empty text). UTF-16 without a BOM and UTF-32 are binary; the fix
of `not_readable` then applies. `decode(data, encoding)` = `data.decode(encoding, errors="replace")`, NUL characters
removed (as today's `text_content`).

Project files (`push_content.py`): `kind` from `sniff(head)`; `text_content` = `decode(data, encoding)` when text and
not larger than `text_max_bytes` (as today), so search and `read_file` work for UTF-16 notes too.

### D5.5 Names check (S9)

`python -m app.cli names check [--project NAME]`: reads folder paths (root excluded) and the newest live file paths
per project, selecting only `project_id`, `path` and (for files) `version` and `sha256` through `sqlalchemy.text()`
queries, not the ORM models, so it runs against the schema before or after 0005. It applies the rule of D3 step 3
(one key space per project for folders and files; two spellings, or a folder and a file, is a clash), prints
`project: Logs/ (folder) ≠ logs/ (folder)` per clash and exits 1 when any, else prints "no names clash (letter case,
folder and file)" and exits 0. The rule is `find_name_clashes(entries) -> list[tuple[Entry, Entry]]` in
`server/app/shared/names.py` (pure, unit-tested); migration 0005 holds a copy of it.

### D5.6 Project setting

`ProjectsService.update_settings(actor, name, data)`: `require(MANAGE_STRUCTURE)`, lock; when the value changes:
update, activity action `update_project` (kind `project`, which the activity check constraint already allows),
commit; answer `ProjectOut` (with `push_creates_folders`) either way. `create(actor, name, description, push_creates_folders)`.

### D5.7 Web

- `lib/tree-model.ts`: `TreeNode = {id: string, label: string, kind: "folder" | "group" | "file", icon?: IconName,
  size?: string, tone?: "fail", badge?: string, marker?: "lock" | "new", markerText?: string, title?: string,
  children: TreeNode[]}`. Builds take `size` from `BuildOut.error_count` (the error lines of its runs).
  - `treeFromPaths(folders, files, options)` (Files; markers: lock on every folder when the setting is off, `new · rN`
    when `created_revision` equals the newest revision);
  - `treeFromBuilds(builds)`: one folder per build (`id = "b:<version>"`, label `version/`, badge `r<revision>`, the
    right-hand slot `size` = `"<n> err"` from the error lines of the build's runs, tone `fail` when n > 0, empty when
    0, as mockup round 2 `builds.html`), files `id = "b:<version>/<name>"` with their size, icon `box` for archives;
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
| `names check` finds a clash during `update.sh` | The update stops before `start.sh`: the old containers keep running on the old image and schema; the VPS clone is already at the new commit. The owner renames one of each pair (web, or `devhub` push and delete), then runs `update.sh` again ("No new commit on main; rebuilding anyway" is expected) |
| An older plugin (0.2.0) | Works; prints `message` (cause + fix); `mkdir --open` still sends `is_open`, which has no effect |
| A newer plugin against an older server | Prints `message`; no `created_folders` printed; `devhub mkdir a/b` with a missing `a/` gets the old server's "Create a/ first" |
| The `live_files` lookup or the folder insert fails in an explicit creation | One transaction: no parent and no folder are stored; the error envelope answers as any other failure |

## D8. Configuration and deploy

- No new environment setting. Limits are constants next to the rules: `MAX_NEW_FOLDERS = 200`
  (`projects/structure.py`), run 100 and build 20 files (`records/domain.py`), `SNIFF_BYTES = 8192`.
- `scripts/prod/update.sh`: after `git pull` and before `start.sh`, build the new server image and run `names
  check` in it against the running database: `docker compose -f compose.yaml -f deploy/compose.prod.yaml build server`
  then `docker compose -f compose.yaml -f deploy/compose.prod.yaml run --rm --no-deps server python -m app.cli names
  check || fail "names clash in the data (listed above); the running version was not touched. Rename one of each
  pair, then run update.sh again"`. (`run` replaces the image's `CMD`, which is where `alembic upgrade head` lives,
  so the check never migrates; `--no-deps` uses the running `db`.) Runbook `deploy/CLAUDE.md` "Update" gains the
  line and the D7 row. (Deploy change: owner's decision, requirements §9.7.)
- Migration 0005 runs at server start as every migration. It sets `push_creates_folders = true` on every existing
  project (the default the owner chose): after the deploy, pushes to `fanatec-core` create folders until an owner
  turns the setting off in Projects → Structure. T17 says so to the owner.
- **Which code runs** (FR-16, D10.21–D10.23). No new environment setting for the owner to fill in: the commit is a
  build argument the scripts compute.
  - `server/Dockerfile`, last stage, after every `COPY`: `ARG DEVHUB_COMMIT=`, `ENV DEVHUB_COMMIT=$DEVHUB_COMMIT`,
    `LABEL org.opencontainers.image.revision=$DEVHUB_COMMIT`. These are metadata layers only, so a new commit
    rebuilds no layer with content and the build cache keeps working.
  - `compose.yaml`, service `server`: `build: {context: ./server, args: {DEVHUB_COMMIT: "${DEVHUB_COMMIT:-}"}}`; the
    image tags become `devhub-server:0.3.0` and `devhub-proxy:0.3.0`.
  - `server/app/config.py`: `Settings.commit: str | None` (from `DEVHUB_COMMIT`); an empty value is `None`; any other
    value must match `^[0-9a-f]{7,40}$`, checked at start like every setting (a wrong value is a build-script bug).
    `meta()` answers `MetaOut` with it.
  - `scripts/prod/start.sh`: `DEVHUB_COMMIT=${DEVHUB_COMMIT:-$(git rev-parse --short HEAD)}` exported before `compose
    up -d --build --wait`; after `/api/ready` answers it reads `$url/api/v1/meta` and exits 1 unless the answered
    `commit` equals `$DEVHUB_COMMIT`: "the server answers commit <x>, expected <y>; the new container did not
    replace the old one (docker compose ps, logs)". `scripts/prod/update.sh` exports `DEVHUB_COMMIT=$new` before its
    `build server`, so the image that ran `names check` is the one `start.sh` starts (same build, from the cache).
  - `scripts/e2e.py` builds with `DEVHUB_COMMIT` = `git rev-parse --short HEAD`; S1 asserts `/api/v1/meta` answers
    it. `scripts/smoke_prod.py` check 4 requires `server_version` and `mcp_path`, prints `version · commit` in its
    PASS line, and with `--commit <sha>` fails when the answered commit differs.
  - `scripts/checks/version_checks.py` (registered in `scripts/check.py`): `SERVER_VERSION` in
    `server/app/config.py` equals `version` in `server/pyproject.toml` and in `web/package.json` and the tags of
    `devhub-server:` and `devhub-proxy:` in `compose.yaml`; a difference fails naming each file and its number.
    `server/uv.lock` and `web/package-lock.json` are refreshed with the bump (`uv lock`, `npm install
    --package-lock-only`). The plugin keeps its own version (`plugin.json`, D10.24).

## D9. Testing strategy

### D9.1 Unit (`server/tests/unit/`)

| File | Covers |
|---|---|
| `test_problem_catalogs.py` | R2: discovery of all catalogs, unique codes, every template formats with sample values, non-empty cause and fix ending with "." |
| `test_error_shape.py` | `AppError.of`, `message`, `to_dict` with and without problems; MCP `format_tool_error` (20-line cap) |
| `test_names.py` | `name_key`: case, NFC vs NFD (`é`), `ß`/`SS`, unchanged ASCII; `find_name_clashes`: two folder spellings, two file spellings, a folder and a file with one path, the root ignored, no clash |
| `test_content_kind.py` | every detector, a pass and a miss (R4 coverage assertion); empty file; cut UTF-8; UTF-16 LE/BE with BOM; UTF-32 LE/BE with BOM → binary; zip, empty zip, 7z, rar, gzip; NUL → binary |
| `test_push_rules.py` | every rule of `PUSH_RULES` and `PUSH_BATCH_RULES` (R4); `plan_push` end to end: new folders parents first with inherited types; setting off; member/owner; dry-run listing; first problem per item only; a file where a folder is and a folder where a live file is (`name_kind_clash`); a tombstoned file's name free for a folder; `logs/` misspelt with the setting off answers `name_case_clash`, not `outside_structure` |
| `test_folder_structure.py` | `FolderIndex` (`missing`, `nearest`, `by_key`), `FOLDER_RULES` (R4), the D5.1 table, rule order (clashes before `creation_allowed`) |
| `test_record_rules.py` | every rule of `RECORD_RULES` (R4) for both policies |

### D9.2 Integration (Postgres, `server/tests/integration/`)

| File | Covers |
|---|---|
| `test_folders_from_push.py` | S1–S3 through REST and MCP: member creates nested folders; dry run lists them; setting off refuses with `outside_structure`; owner flips the setting (and a member cannot); explicit creation matrix (role × setting, status and problem code of D2.2's table); explicit `POST …/folders` of `a/b/c` creates `a`, `a/b` with inherited types and `c` with the given ones; explicit creation where a live file has the folder's key → 409 `name_kind_clash`; case clashes with folders, with live files and inside one push; 201 new folders refused; a failure injected after `add_folders` (monkeypatch, as `test_database_errors.py` does) leaves no folder; `created_revision` set; a retry with the same `client_key` answers the same `created_folders`; `PATCH` with an unknown field → 422, the same value → no activity row |
| `test_record_files.py` | S4–S5: kinds of exe, zip, md, UTF-16 log; build `file_lines`; run of only a zip (`errors_counted` false); `read_run_log` and REST lines on an archive → `not_readable` with the pull command; names with `/`, case clashes and 101 run files refused with all problems |
| `test_error_envelope.py` | R1 at the edges: one sample per REST handler (app error, validation, 404 route, 405, database down, unexpected) and per MCP path (app error with problems, argument validation, unexpected) has `cause` and `fix`; validation problems carry `path` and `where` with one value |
| `test_migration_0005.py` | backfill of `path_key` and `kind`; a case clash of two folders at 0004 stops the upgrade and leaves 0004; so does a folder and a live file with one path |
| existing tests | updated where they compare message texts |

### D9.3 Plugin (`clients/claude-code-plugin/tests/`)

`test_record_files.py` (folder, missing path, case clash, Windows and POSIX zip commands, nothing sent to the fake
hub), `test_error_output.py` (cause, fix, problems; a 0.2.0 answer without cause; `--json` carries them), the
existing `test_http_client.py` for `ApiError`, and `test_folder_commands.py` (new, on `fake_hub.py`): `push` prints
`created folders:` when the answer lists any and nothing when it has none or lacks the field; `mkdir --open` exits
2.

### D9.4 Web

`tree-model.test.ts` (each adapter: grouping, ordering, `–`, markers), `ErrorState` and folder dialog tests (cause,
fix, field problem), stories for `FileKindPanel`, `ProjectTreeHeader` and the new `Tree` inputs.

### D9.5 E2E (`python scripts/e2e.py`)

- New `scripts/e2e_support/scenarios_records.py`: **S17 folders from a push** (a member's MCP `push_files` into
  `Logs/E2E-1/notes/` creates both folders; the owner turns the setting off over REST; the same push to a new folder
  is refused with `outside_structure` and its fix; on again; a push to `logs/…` is refused with `name_case_clash`;
  `devhub push` prints the created folders; the member's `devhub mkdir Logs/E2E-2/deep` creates `Logs/E2E-2/` too); **S18 files of builds and runs** (CLI `publish-build` of an exe-like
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
| D10.1 | Every error has a cause and a fix; reasons live in per-module catalogs; top-level codes unchanged; all 104 existing errors converted | Only new errors; free-text messages | The owner's requirement 2 is about what agents receive, from any tool; one type-checked rule covers all and cannot decay | owner (principle and §9.1, 2026-12-19), agent (shape) |
| D10.2 | Push, record, folder and content decisions are ordered tuples of pure functions with coverage tests | `if` chains inside services; a plugin framework | Adding a case is one function and one test; nothing hidden; no framework to learn | agent |
| D10.3 | A table-less module `records` for the files of builds and runs | Keep the rules in `builds` and import them from `runs` (today); put intake in `shared` | `shared` holds no I/O; builds and runs stop depending on each other for a rule; the next record kind reuses it | agent |
| D10.4 | `name_key` = NFC + casefold, computed in Python and stored in `path_key` | SQL `lower()`; citext | One definition for code, migration and checks; `lower()` and casefold differ outside ASCII | agent |
| D10.5 | Content kind from the first 8 KB; UTF-16 only with a BOM; archives by signature (zip, 7z, rar, gzip) | Extension only; full decode; `python-magic` | Content beats extensions, needs no dependency, and is cheap; BOM-less UTF-16 is rare and stays readable after conversion | agent; owner (§9.2, 2026-12-19) |
| D10.6 | Folders created by a push are inserted in the push transaction by `FoldersService.add_folders` | A second request; folders created before the plan is checked | All or nothing; one lock; no orphan folders | agent |
| D10.7 | Folder operations take the project lock | Rely on the unique constraint only | A push and a dialog see a consistent structure; the constraint stays as the backstop | agent |
| D10.8 | `ProjectsService` keeps project use cases; folder use cases move to `FoldersService` in the same module | One growing service (216 lines before this plan) | Size rule; one reason to change per service | agent |
| D10.9 | One generic `Tree` with model adapters | A tree component per page | Same look and keyboard everywhere; a new tree is a pure adapter with a unit test | agent |
| D10.10 | Kinds of rows stored before 0005 are guessed from stored text and extensions | Re-reading every blob in the migration | A migration must not depend on the remote store; production holds few such rows | agent |
| D10.11 | Server and plugin 0.3.0, `min_plugin_version` 0.2.0 | Force the new plugin | Additive contract: the old plugin keeps working | agent |
| D10.12 | `names check` before the new version starts in `update.sh` | Let the migration fail at start | A failing migration would leave production down until fixed | owner (§9.7, 2026-12-19) |
| D10.13 | The MCP server's `INSTRUCTIONS` change with the tools and join the MCP snapshot (`contracts.py`) | Leave them out of the snapshot | They still said "structure only its owners change", which nothing checked; agents read them at `initialize` | agent (review of the draft, owner 2026-12-19) |
| D10.14 | A folder and a live file never share a key; explicit creation sees files through an injected `LiveFileLookup` | An edge `projects → files` (a cycle); a narrower FR-5 | Windows refuses a folder and a file with one name on pull; the lookup is the existing pattern (`build_revision`, I7 of plan 003) | owner ("apply theo cách bạn khuyên", 2026-12-19) |
| D10.15 | Explicit creation makes missing parents for whoever may create the folder (owners always, members when on); `folders:init` stays owner-only | Parents only when the setting is on; one level at a time (today) | An owner may create each parent anyway, so making them in one step only removes clicks; one rule for push and explicit creation | owner ("Có", 2026-12-19), agent (owners when off, `init`) |
| D10.16 | Each new refusal has a fixed class and status (D2.2 table) | Leave it to the implementation | Clients read problem codes, but the status must not change by accident between paths | agent |
| D10.17 | A retry of a stored push answers `created_folders` from `folders.created_revision` | Answer `[]` | The same call must give the same answer (principle 6) | agent |
| D10.18 | Validation problems keep `where` next to `path` | Rename to `path` only | Rule 6: contracts are additive, even where no known client reads the field | agent |
| D10.19 | Folder clash rules run before `creation_allowed` | Permission first | A misspelt `logs/` with the setting off is answered with the spelling to use, the one fix that works | agent |
| D10.20 | The push codes for a twice-listed path and a bad sha256 become `listed_twice` and `invalid_sha256` | Keep `invalid_path` for both | Problem codes become a contract with ADR 0014; precise codes now, before the contract applies; no client reads them | agent |
| D10.21 | `/api/v1/meta` answers `commit` next to the version; the web, `devhub status` and the deploy show or check it | A: keep the hand-set version only; C: a number that counts deploys | Nothing told which deploy ran (the web said 0.2.0 after plan 005 G1–G4 were live); a release version must keep its meaning for plugin compatibility, so the commit is added beside it | owner (§9.8, "tôi chọn B", 2026-12-19) |
| D10.22 | The commit is baked into the image (build argument, `ENV`, OCI label) | An environment value set by `update.sh` at `up` | The image tells the truth however it is started (a plain `docker compose up` cannot show a wrong commit); `docker image inspect` shows it too | agent |
| D10.23 | One version number for server, web and image tags, held by a check | Read it at run time from package metadata | The web build and `compose.yaml` cannot read Python; a check covers all four places and fails before a commit | agent |
| D10.24 | Plugin changes after the early deploy ship as 0.3.1 | Change 0.3.0 again | 0.3.0 already reached users on 2026-12-19; a changed release under the same number would not be fetched | agent |

## D11. Risks and open points

| Risk | How we notice | Fallback |
|---|---|---|
| Converting 104 errors changes texts that tests or the web compare | `check.py --full`, e2e S10, S11 | Update the tests to the new texts; the web shows `cause` and `fix` instead of matching strings |
| Casefold differs from Windows' own case table for rare characters | A user reports two names Windows still merges | Add a rule to `PUSH_RULES` with the extra mapping; nothing else changes |
| A BOM-less UTF-16 log shows as binary | `not_readable` on a log the user knows is text | Convert to UTF-8 (the fix says how) or add a detector (D1.1) |
| Runs grouped by build split across pages | A build group continues after "Load more" | The adapter merges groups across loaded pages; acceptable for the MVP |
| Old rows with a guessed kind | A file shown as binary that is text | Re-push the file; a backfill job is not worth it at today's volume |
| Folders created by typos | Odd folders in Structure | Owners turn the setting off or delete empty folders; renaming is in the backlog |
| Production holds a clash that cannot be renamed: two folder spellings, or a folder and a file, where both sides have file history (a folder with history cannot be deleted, and there is no rename) | The read-only precheck of tasks §0 (before T6) on production; at the latest `names check` in `update.sh` | Stop point: the agent designs a one-off data step for the listed rows (move the versions of one spelling under the other) as a "Changed:" note, and the owner approves it before T6 |
| The error envelope is not in the OpenAPI document | A client generator does not type `cause` and `fix` | The web types it by hand in `lib/api.ts` (as today); describing it in OpenAPI is a later additive change |
