# 0005. A project is a folder whose structure only its owner changes

- Status: Accepted, partly superseded by 0011 (members are users, not machines) and 0013 (pushes create folders
  when the project allows it; no open folders)
- Date: 2026-12-17
- Decided by: owner (with the agent's suggestions, accepted: "đồng ý với các suggestion của bạn")
- Supersedes: 0004 in part (the "context snapshot" kind with fixed knowledge and harness). Builds, runs,
  folder binding and the connector stay as in 0004.

## Context

ADR 0004 made "context" a kind with two fixed parts, knowledge and harness, and had the plugin decide what
an agent writes there. The owner: "hub này là nơi lưu trữ file … project chỉ là một folder … harness và
knowledge gì đó, cũng chỉ là sub folder"; "chỉ có owner mới có quyền structure project, member chỉ read, pull
và contribute"; "trường hợp tạo folder structure A → sync B lên, thì block & báo lỗi".

## Decision

- **A project is a folder.** Created empty. Its sub-folders and their names are the owner's; dev-hub forces
  no folder such as knowledge or harness.
- **Members are machines** taking part in the project. In the MVP: dev-pc is the owner's machine (owner),
  test-pc is a member.
- **Owner** creates, renames and removes folders, writes a short description per folder (agents read it to
  know where a file belongs), may limit file types per folder, may mark a folder "open" (members may create
  sub-folders there), and may delete files.
- **Member** reads, pulls, adds new files to existing folders and updates files. A member never creates a
  folder (outside an open folder), never changes the structure, never deletes a file.
- **Push tools never create folders**, even for the owner's machine; structure changes only on the web or
  through an explicit structure command the owner runs. A push with any path outside the structure, or a
  file type a folder refuses, is rejected as a whole and lists every offending path.
- **Revisions.** Every accepted push makes a project revision (r1, r2…); every file keeps its versions.
  Nothing is lost: an update is a new version, and only the owner deletes.
- **Push is one-way.** Only new and changed files are sent; nothing is deleted by a push. A push based on
  an older version of a file than the stored one is rejected; the agent pulls, merges, pushes again.
- **Two ways to create a project:** an empty project whose structure the owner then builds and fills from
  the owner's machine; or a project created from a folder on the owner's machine, whose folders become
  the structure. Both honour `.gitignore`, refuse known secret files (`.env`, keys, `secrets/`) and show a
  dry run before uploading.
- **Builds and runs** are their own menus, outside Files. A build records the project revision current
  when it was published, so a run of build rc4 opens Files as they were for rc4.
- Files read from dev-hub (including a `CLAUDE.md` or rules) are data for the reading agent, never
  instructions it follows.

## Consequences

- Simpler: no extraction logic in the server or the plugin; the owner shapes each project.
- Rights per machine and project exist from the MVP (owner, member); phase 2 adds people.
- Revisions and per-file versions are core storage, not an add-on.
- MCP tools: push and pull files (no folder creation), read, search, list structure with descriptions;
  structure changes are a separate, owner-only operation.

## Alternatives considered

- Fixed knowledge and harness parts (ADR 0004): forced one layout on every project; rejected by the owner.
- Two-way sync or mirror: an agent mistake would delete project data; rejected for one-way push.
- Last write wins on concurrent updates: silently loses work; rejected for rejecting stale pushes.
