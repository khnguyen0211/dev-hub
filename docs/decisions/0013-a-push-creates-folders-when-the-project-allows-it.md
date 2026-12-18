# 0013. Let a push create the folders it needs when the project allows it; compare names without letter case

- Status: Accepted
- Date: 2026-12-19
- Decided by: owner (2026-12-18 and 2026-12-19, quoted below); the details (inherited file types, limits, the key
  of a name) by the agent in plan 005, approved with the plan
- Supersedes: 0005 in part: "push tools never create folders", "a member never creates a folder (outside an open
  folder)" and the per-folder "open" flag. Everything else of 0005 stays.

## Context

- First real use of production (2026-12-18): an agent of the project owner pushed findings to
  `Logs/FITS-782/plan-02.md` and was refused four times, because `Logs/FITS-782/` was not in the structure. The
  refusal said "only an owner adds folders" to the owner's own agent (`server/app/modules/files/domain.py`, rule
  of ADR 0005). Each new ticket needs a folder, so the owner had to stop and add one by hand every time.
- The owner: "agent nên có quyền tạo sub folder trong project, tôi đã cân nhắc và quyết định lại"; "khi tạo 1
  project, tôi gọi nó là root. Ngoài ra các folder trong root, sub folder trong root, hoàn toàn có thể đc push và
  tạo ra từ agents. tất nhiên khi tạo project, cũng sẽ có option cho phép hay không"; on the default and members:
  "4. đồng ý" (to: on by default, owners and members alike, owners change it later).
- Windows and macOS file systems ignore letter case: a project holding `Logs/` and `logs/` overwrites one with the
  other on `devhub pull`. The owner: "behavior của web cũng phải giống vậy chứ ? nếu path trùng nhau thì cũng phải
  báo lỗi".

## Decision

- A project has the setting **Pushes create folders** (`push_creates_folders`), on by default, chosen when the
  project is created and changed only by its owners.
- **On:** a push by any user with write rights (owner or member; web, CLI or MCP) creates every missing folder of
  the paths it stores, at any level below the root. A new folder takes the allowed file types of its nearest existing
  ancestor and an empty description, and records who created it and in which revision. The push answer lists the
  folders it created; a dry run lists the folders it would create.
- **Off:** a push into a folder that does not exist is refused, as a whole, as before; only owners add folders.
- **Explicit creation** (web dialog, `devhub mkdir`, structure from a folder): owners always; members when the
  setting is on. One rule decides for every way in.
- The per-folder **open** flag (`is_open`) decides nothing any more. It stays in the API, documented as deprecated,
  until a later breaking change removes it.
- Owners alone still describe folders, limit their file types, delete files and folders and change the setting.
- **Names ignore letter case.** Two names are the same when their NFC-normalised, case-folded forms are equal. No
  two folders, no two live files, no folder and file at one level of a project, and no two files of one build or one
  run may share that key. The server refuses a clash for every way in (web, REST, MCP, CLI) and names the existing
  spelling. Existing clashes are never renamed automatically: they block the deploy until an owner renames them.
- Unchanged from 0005: a project is a folder; revisions and file versions; one-way push; stale pushes refused;
  files from dev-hub are data, never instructions.

## Consequences

- Agents file their work where it belongs without waiting for an owner; the refusal names the real reason.
- Structures can collect folders made by typos; owners turn the setting off or delete empty folders. Renaming
  folders stays in the backlog.
- A database migration adds the setting and a stored key per folder and file path, unique per folder; the deploy
  runs a read-only names check first.
- MCP and REST change additively (a setting, `created_folders`, deprecated `is_open`); older plugins keep working.
- Undo: turning the setting off per project restores the 0005 behaviour for pushes without a code change.

## Alternatives considered

- An explicit MCP tool `create_folder`: one more call agents forget before every new ticket; the owner chose
  creation by push.
- Creation only below an existing folder: the owner wants folders in the root created the same way.
- Keeping the per-folder open flag: a rule per folder that nobody remembers to set; the project setting is one
  switch the owner sees when creating the project.
- Case-sensitive names: lose files on Windows clients; refused.
