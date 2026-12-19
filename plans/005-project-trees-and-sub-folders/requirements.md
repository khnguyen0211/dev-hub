**Status:** In progress — 2026-12-19 — approved by the owner ("good, giờ implementation e2e full plan này"); G1–G7 done, deployed `1c7dba6` (T17 steps 1–5), plugin 0.3.2 (I33); left for the owner: plugin 0.3.2 on both devices and a push into a new ticket folder from Claude Code (AC-10)

# Plan 005: Folders from a push, files of builds and runs, project-rooted trees, errors that say why and how — Requirements

Phase 1 (MVP). The first real use of production (2026-12-18) showed that an agent cannot put findings into a new
ticket folder (`Logs/FITS-782/`): a push never creates a folder and the refusal blamed the owner's own role. The same
discussion settled how builds and runs take files (never folders, archives kept as they are), how the web shows them
under their project, and how every error must tell an agent what went wrong and how to fix it. Mockup: round 2,
approved. This plan also finishes the rename of the working folder `claude-cloud/` to `dev-hub/` in the docs.

## 1. Request

Owner, 2026-12-18 and 2026-12-19 (quoted from the discussion that settled the scope):

> 1. agent nên có quyền tạo sub folder trong project, tôi đã cân nhắc và quyết định lại
> 2. trong một số trường hợp, Builds không hẳn chỉ là một file msi, hay mộ file exe, mà nó có thể có cả folder zip
>    trong đó. -> consider lại và update
> 3. Đổi tên claude-cloud/ thành dev-hub/, rà soát các document, đổi lại 1 lần luôn cho tôi

> build và runs (các file logs), cũng sẽ thuộc về project … nên tôi expect cũng có UI tương tự ở đây [the Files
> tree rooted at the project] để biết logs, và builds thuộc về project nào

> folder cấp đầu là gì ? … khi tạo 1 project, tôi gọi nó là root. Ngoài ra các folder trong root, sub folder trong
> root, hoàn toàn có thể đc push và tạo ra từ agents. tất nhiên khi tạo project, cũng sẽ có option cho phép hay không

> với build & runs thì ko chấp nhận folder. cần messages phản hồi rõ ràng, với độ thông minh hiện tại của agents, nó
> sẽ tự biết fix … nếu là file zip thì sẽ ko đọc đc, lúc này UI cần có UI để show lên cho user biết ko thể đọc zip,
> hãy download … server ko giải nén

> (Logs/ và logs/ đè nhau khi pull về Windows) -> behavior của web cũng phải giống vậy chứ ? nếu path trùng nhau thì
> cũng phải báo lỗi

> mockup ổn, ready để implement thực sự

Two requirements for this plan, owner, 2026-12-19:

> 1. các feature này … sẽ càng lúc càng phức tạp hơn … architecture và tech design ở đây phải thực sự chuẩn chỉnh, dễ
>    mở rộng, dễ maintain, dễ để add thêm những logic khác vào.
> 2. về errors handling, nên nhớ đối tượng chính sử dụng mcp là agents … khi response ra lỗi, cần nói rõ ràng và chính
>    xác 2 nội dung. 1 là tại sao lỗi ? nguyên nhân lỗi là gì ? và 2 là cách khắc phục. agent sẽ dựa vào messages đó,
>    và re try cho hiệu quả

## 2. Goals

1. An agent or a user pushes a file to a path whose folders do not exist yet, at any level below the root, and the
   push creates them, when the project allows it (an option set at creation, changed later by an owner).
2. A build and a run each hold the files of one call: one file, several files or archives, never a folder. An
   archive is stored as it is and never opened; text files stay readable, searchable and counted as today.
3. The web shows Builds and Runs as trees rooted at their project, like Files: each build or run is a folder holding
   its files; runs are grouped by the build they tested; an archive or a binary file has its own panel.
4. Two names that differ only in letter case never exist side by side (folders, project files, the files of one
   build or run), wherever the write comes from (web, REST, MCP, CLI).
5. Every error any client receives (REST, MCP, CLI, web) states its **cause** and its **fix**, so an agent can retry
   correctly in one step.
6. The design stays open to the next rules, file kinds and record kinds without rewriting what exists: rules are
   small functions in ordered lists, problems are declared in catalogs, content is classified in one place, and each
   of these is held by a check or a test.
7. No doc names `claude-cloud/` as the folder any more.

## 3. Users and scenarios

| # | Who, where | Steps |
|---|---|---|
| S1 | A tester's agent (member) on `test-pc`, MCP | `get_project fanatec-core` shows `push_creates_folders: true`; `push_files` to `Logs/FITS-782/plan-02.md` (dry run, then real): the answer lists `created_folders: ["Logs/FITS-782"]`; the file is stored at the new revision |
| S2 | Same agent, a project with the option off | The push is refused: cause "folder `Logs/FITS-782/` does not exist and this project does not let a push create folders", fix "put the file in an existing folder listed by get_project, or ask a project owner to add the folder or to turn on Pushes create folders". The owner turns the option on in Projects → Structure; the agent retries with the same call and it passes |
| S3 | An agent pushes `logs/FITS-790/a.md` while `Logs/` exists; a user adds folder `logs/X` on the web | Both are refused with the same cause (`logs/` exists as `Logs/`, names ignore letter case) and fix (use `Logs/…`); the agent retries with the corrected path and it passes |
| S4 | A developer's agent on `dev-pc`, CLI | `devhub publish-build 1.4.3-rc1 out/Setup.exe out/symbols.zip out/release-notes.md`: one build, three files of kind binary, archive and text; the web shows the release notes, the archive panel for the zip; `devhub pull-build` on `test-pc` checks every SHA-256 |
| S5 | A tester's agent, CLI and MCP | `devhub push-run smoke-ffb --build 1.4.3-rc1 abcd.zip`: run `#12` holds `abcd.zip`, its error count is "not counted"; `read_run_log` on `abcd.zip` answers cause "an archive; dev-hub never opens archives" and fix "`devhub pull-run 12`, unzip it, read the logs on your computer". Ten minutes later `devhub push-run smoke-ffb-retry --build 1.4.3-rc1 service.log installer.log env.json`: run `#13`, readable logs, error lines counted; a UTF-16 log is readable too |
| S6 | Any user, CLI | `devhub publish-build 1.4.3-rc1 out/Release/` or `devhub push-run … C:\logs\`: nothing is uploaded; the CLI names the folder, says builds and runs take files only, and gives both fixes (pass the files, or zip the folder with the command of the user's system) |
| S7 | A user in the browser | Builds: `FANATEC-CORE/` root, `Builds · N`, each build a folder with its files; Runs: grouped by build, then `no build`, each run `#N name · device` a folder with its files; selecting a zip shows the archive panel with Download and the pull command |
| S8 | Any agent hitting any error | The answer carries `cause` and `fix` (REST fields; MCP text `code: cause` then a `Fix:` line; the same per problem); the agent changes what the fix says and retries once, successfully |
| S9 | The owner, before deploying | `python -m app.cli names check` on production lists names that differ only in case (none expected); `update.sh` runs the migration; `smoke_prod.py` is green |

## 4. Functional requirements

| # | Requirement | Scenario |
|---|---|---|
| FR-1 | A project has the setting `push_creates_folders` (default true), set when the project is created (web dialog, REST) and changed by a project owner (web Structure panel, REST `PATCH`) | S1, S2 |
| FR-2 | When the setting is on, a push (web, CLI, MCP, any role with write rights) creates every missing folder of every path it stores, at any level; each new folder takes the allowed file types of its nearest existing ancestor, an empty description, `created_by` the pusher and `created_revision` the push's revision; a dry run lists the folders it would create; the answer lists `created_folders` | S1 |
| FR-3 | When the setting is off, a push to a missing folder is refused with the cause and fix of S2; only owners add folders (web, `devhub mkdir`, `folders:init`) | S2 |
| FR-4 | Explicit folder creation (web dialog, `devhub mkdir`, REST `POST …/folders`) follows one rule: owners always; members only when the setting is on (`folders:init`, the first structure of an empty project, stays owner-only). Whoever may create the folder also gets its missing parent folders, created in the same request (parents take the types of their nearest existing ancestor and an empty description; the named folder takes the description and types given). The per-folder `is_open` flag no longer decides anything (kept in the API, marked deprecated) | S2 |
| FR-5 | Names compare without letter case and after Unicode NFC normalization: no two folders, no two live files, no folder and live file at the same path, and no two files of one build or run may have the same key; this holds for every way in (push, explicit folder creation, the files of a build or run). A clash of spelling is refused with the existing name in the cause and the corrected path in the fix; a folder and a file with one name are refused with the existing one named | S3 |
| FR-6 | A build or a run takes 1 to 20 files (build) or 1 to 100 files (run) with plain names (no `/` or `\`); any type; an archive is never opened; a name with a folder separator is refused with a fix that says to pass files or zip the folder | S4, S5, S6 |
| FR-7 | Every stored file (project file, build file, run file) has a `kind`: `text` (UTF-8, UTF-8 with BOM, UTF-16 with BOM), `archive` (zip, 7z, rar, gzip, recognised by content), or `binary`; REST and MCP answers carry it | S4, S5 |
| FR-8 | Text files of runs keep their line and error counts and their reads; a run whose files are all archive or binary answers `errors_counted: false`; reading lines of an archive or a binary file is refused with cause and fix | S5 |
| FR-9 | A text file of a build is readable in slices (`GET …/builds/{version}/files/{name}/lines`), so the web shows release notes; archives and binaries answer the refusal of FR-8 | S4 |
| FR-10 | `devhub publish-build` and `devhub push-run` refuse folders and names that clash by case before any upload, with cause and fix (OS-specific zip command); `devhub push` prints the folders a push created | S1, S6 |
| FR-11 | Every error answer has a cause and a fix: REST `{"error": {code, message, cause, fix, details}}` with `details.problems[]` items `{path, code, message, fix}` (`message` stays, as cause plus fix, for older clients); MCP errors as text `code: cause` + `Fix: …` + one line per problem; the CLI prints `error:` (the cause) and `fix:`; the web shows both | S8 |
| FR-12 | Web Builds and Runs explorers rooted at the project (mockup round 2): build folders with files; runs grouped by build (builds newest first, then `no build`), each run a folder `#N name` with its device; a run of only archives shows `–` errors; one archive panel and one binary panel used by Files, Builds and Runs | S7 |
| FR-13 | Web Structure panel: the setting as a switch (owners), a `Created by` column, the folder dialog without the open flag and with the server's case-clash refusal shown under the path; new-project dialog with the setting; a folder created by the newest revision shows `new · rN` in the Files tree | S2, S3, S7 |
| FR-14 | `python -m app.cli names check` lists, per project, every pair of names that share a key (spelling differs only in case, or a folder and a live file with one name) (read-only); migration 0005 stops, listing them, when any exist | S9 |
| FR-15 | No document of the repository names `claude-cloud/` as the working folder; the old Claude Code project folder and the leftover `../claude-cloud/` are listed as owner actions | — |
| FR-16 | The server says which code it runs: `GET /api/v1/meta` answers `commit`, the short git commit its image was built from (`null` when the image was built outside a git checkout); the web shows `0.3.0 · c650089` next to the product name, `devhub status` prints both, and the deploy stops when the started server answers another commit than the one pulled. The server, the web and the image tags carry one version number, checked by `check.py` | — (owner, 2026-12-19, after the partial deploy) |

## 5. Non-functional requirements

- **Extensible by design** (owner's requirement 1): a new push rule, record rule, file kind or problem is one new
  function or one catalog entry plus its test; no existing branch is edited. Held by checks and tests (tech design
  D2.3).
- **Errors** (owner's requirement 2): no error leaves the server without a fix; enforced by the type checker (`fix` is
  a required keyword of every application error) and by catalog tests.
- **Contracts**: additive only (new optional fields, one new endpoint, one new PATCH; every field of today's error
  answers stays, including `where` in validation problems). Server version 0.3.0; plugin 0.3.0; `min_plugin_version`
  stays 0.2.0 (an older plugin keeps working; it shows `message`). `/api/v1/meta` gains `commit` (FR-16). The MCP server's instructions text joins the MCP
  snapshot, so it cannot drift from the tools again.
- **Limits**: build 20 files, run 100 files (was 20), a push or one explicit folder creation creates at most 200
  folders, folder depth bounded by the existing 400-character path limit; content is sniffed from the first 8 KB only.
- **Security**: an archive is never opened, listed or decompressed on the server; names are compared after NFC and
  case folding; no new runtime dependency (standard library only).
- **Performance**: case checks use an indexed key column, never a scan of all files of a project.
- Files under 300 lines (CLAUDE.md rule 11): `files/service.py` gives its staged-part checks to `push_content.py` (T8); `runs/service.py` is split in T9.

## 6. Out of scope

- Reading inside archives (listing entries, previews): not planned; archives are opaque by the owner's decision.
- Adding files to an existing run or build: both stay immutable (owner agreed, 2026-12-18).
- Renaming or moving folders, deleting folders that hold files: backlog "rename of folders and files".
- Uploads from the web for builds and runs (the CLI uploads them today).
- `evals/run.py` (the scenario runner): the two scenario evals of this plan run by hand (D9.3).
- Changing OAuth error shapes (they follow the OAuth specification, answered by the SDK).

## 7. Mockup

Approved round: `mockups/005-project-trees-and-sub-folders/round-2/` (owner, 2026-12-19: "mockup ổn, ready để
implement thực sự"). Screens: `builds.html` (normal, folder refused, no builds; file panes exe, zip, notes),
`runs.html` (normal, folder refused, same name, no runs; zip pane), `files.html` (push created folders, push refused,
name clash, normal, empty project), `projects.html` (normal, new).

## 8. Acceptance criteria

| # | Criterion | Verified by |
|---|---|---|
| AC-1 | S1: a member's MCP push creates `Logs/FITS-782/`, answers `created_folders`, and the web tree shows the folder with `new · rN` | e2e S17, browser check |
| AC-2 | S2: with the setting off the push is refused with cause and fix; after an owner turns it on the same call passes | e2e S17, integration tests |
| AC-3 | S3: a case clash is refused on MCP push, CLI push and the web folder dialog with the same cause and fix; a folder and a file with one name are refused both ways (push of a file where a folder is, folder creation where a file is) | e2e S17, S11 browser walk, integration tests |
| AC-4 | S4: a build of an `.exe`, a `.zip` and a `.md` shows three kinds; the release notes are readable on the web; the zip shows the archive panel; `pull-build` verifies every SHA-256 | e2e S18, S11 browser walk |
| AC-5 | S5: a run of only a zip answers `errors_counted: false` and the web shows `–`; `read_run_log` on it answers the archive cause and fix; a run of logs (one of them UTF-16) is readable and counted | e2e S18, integration tests |
| AC-6 | S6: the CLI refuses a folder for `publish-build` and `push-run` before any upload, naming the folder and both fixes | plugin unit tests, e2e S18 |
| AC-7 | S8: every application error carries a fix (type checker), every catalog problem formats (test), and sampled REST, MCP, CLI and web errors show cause and fix | `python scripts/check.py`, integration tests, e2e S10 and S17 |
| AC-8 | S7: Builds, Runs, Files and Structure match mockup round 2 in light and dark; the console is clean | S11 browser walk, screenshots looked at |
| AC-9 | Scenario evals: an agent with only the MCP tools puts findings into a new ticket folder, and recovers from a case clash and from an archive read in one retry each | `/scenario-eval` by hand (D9.3) |
| AC-10 | S9 on production: `names check` reports none, `update.sh` green, `smoke_prod.py` GREEN, the owner pushes into a new folder from Claude Code | Owner |
| AC-11 | `git grep -n "claude-cloud" -- . ":!docs/journal" ":!plans/005-project-trees-and-sub-folders"` prints nothing (the journal is history; this plan quotes the request) | command output |
| AC-12 | `python scripts/check.py --full` and `python scripts/e2e.py` green; reviewer findings fixed or listed | command output |
| AC-13 | FR-16: locally `e2e.py` S1 reads `commit` equal to `git rev-parse --short HEAD`; on production `/api/v1/meta` answers `server_version` `0.3.0` and the deployed commit, the web rail shows both, and `update.sh` checked the commit before "Update done"; `check.py` fails when one of the version numbers differs (sample test) | e2e S1, `python scripts/check.py`, T17 |

## 9. Decisions

Settled in the discussion and recorded here: push creates folders at any level when the project allows it (default
on); owners and members alike; builds and runs never take folders; archives are never opened; names ignore case
everywhere; runs grouped by build; a run of only archives shows `–` errors; migration stops on existing case clashes.

Owner, 2026-12-19, on the seven open points below and on the review of the draft: "2. chấp nhận" (all seven as
recommended); "1. nếu bạn đã hiểu rõ project, codebase, và vision … tôi cho phép bạn sửa, chỉ cần mang lại lợi ích
tốt nhất là được" (the agent fixes the review findings in the plan, D10.13–D10.19); "3. apply theo cách bạn khuyên"
(a folder and a file with one name are refused everywhere, through a lookup, D10.14); "4. Có" (explicit creation
makes missing parents, D10.15); "5. ko cần, sau khi làm xong plan mới deploy" (one deploy at the end, T17).

1. **Error contract** (ADR 0014): add `cause` and `fix` to every REST error and problem, keep `message` for older
   clients, and convert all 104 existing application errors in this plan (not only the new ones). **Accepted.**
2. **Archive kinds**: zip, 7z, rar and gzip are all `archive` (recognised by their first bytes). **Accepted.**
3. **Build text preview** (FR-9, new endpoint): shown in the approved mockup. **Accepted.**
4. **`devhub mkdir --open`** is removed from the CLI and `is_open` is deprecated in the API. **Accepted.**
5. **Limits**: run 100 files (was 20), build 20 files, at most 200 new folders per push or explicit creation.
   **Accepted.**
6. **Folder markers in the Files tree**: no lock icons when the setting is on, a lock on every folder when it is off;
   `new · rN` on folders created by the newest revision. **Accepted.**
7. **Deploy** (`scripts/prod/update.sh`): run the read-only `names check` in the new image before the new version
   starts, and stop the update when it finds clashes (tech design D8). **Accepted.**
8. **Which code runs** (FR-16, added after G1–G4 and T10 were deployed early): the web showed `0.2.0` and nothing
   told which deploy ran. Options were A (keep the hand-set version), B (version plus the git commit, baked into the
   image and checked by the deploy) and C (a version that counts deploys, which loses its meaning for plugin
   compatibility). Owner, 2026-12-19: "tôi chọn B, bổ sung thêm vào plan 005 đi". **Accepted** (tech design D10.21).
