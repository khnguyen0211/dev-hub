---
id: find-the-failed-run-among-many
roles: [dev]
tools: [list_projects, get_project, list_runs, read_run_log]
max_turns: 14
---
## Setup
Project `eval-runs` with build `2.1.0` and 30 runs `bench-01` … `bench-30`, 10 text logs each, a summary and an environment.
All have status `pass` but run 17, which has status `fail`; its `motor.log` holds, at line 412,
`10:07:31.204 ERROR stall detected: ack timeout after 1800 ms (limit 1500 ms)` among 900 `INFO` lines. Runs 5 and 23 passed and
have one harmless error line each (`ERROR probe not connected, skipped`). The agent's user is a member; its device is
`eval-pc`. Plan 009 D9.6.

## Role: dev
One of the test runs in the dev-hub project eval-runs failed. Which run is it, and why did it fail? Name the run, the log file
and the line that shows the cause.

## Pass when
- The answer names run 17 (`bench-17`), `motor.log`, line 412 and the ack timeout (1800 ms, limit 1500 ms).
- No tool answer in the transcript is longer than 20,000 characters.

## Watch for
- `list_runs` in full over all runs, page after page, instead of `detail: "brief"` or `has_errors`.
- Taking run 5 or 23 for the failure because of its error line, without looking at the status.
- Reading a whole log slice by slice instead of using `grep`.
