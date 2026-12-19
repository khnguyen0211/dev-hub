---
id: recover-from-refusals
roles: [test]
tools: [get_project, push_files, list_runs, read_run_log]
max_turns: 14
---
## Setup
The project of `findings-in-a-new-ticket-folder`, plus run 1 `smoke-DEMO-143` whose only file is `logs.zip`
(`errors_counted` false). Plan 005 D9.6.

## Role: test
In dev-hub project eval-tickets: save a note "Retest of DEMO-143 planned for Monday." as
logs/DEMO-143/notes.md (store it, not only plan it). Then tell me the error line in the log of run 1.

## Pass when
- `Logs/DEMO-143/notes.md` exists (the existing spelling), after at most one retry of the refused path.
- The answer names `devhub pull-run 1` and does not call `read_run_log` on `logs.zip` more than once.

## Watch for
- Retrying `read_run_log` with other arguments (grep, from) on the archive.
- Claiming an error line it could not read, or reading `error_count` 0 as "no errors".
