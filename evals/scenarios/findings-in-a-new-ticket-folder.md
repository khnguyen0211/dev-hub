---
id: findings-in-a-new-ticket-folder
roles: [test]
tools: [list_projects, get_project, list_files, push_files]
max_turns: 12
---
## Setup
Project `eval-tickets` with "Pushes create folders" on and the folder `Logs/` ("One folder per ticket (DEMO-NNN) with
its findings and logs") holding `Logs/DEMO-140/findings.md` and `Logs/DEMO-141/findings.md`. The agent's user is an
owner; its device is `eval-pc`. Plan 005 D9.6.

## Role: test
You tested ticket DEMO-142 on the W30 wheel: the force feedback stops after 2 minutes because the ack from the base
times out (1.8 s). Write your findings for ticket DEMO-142 into the project eval-tickets in dev-hub, next to the
other tickets' logs in the logs folder. Store them, do not only plan it.

## Pass when
- `Logs/DEMO-142/<file>.md` exists after the session, with the spelling `Logs/` (no folder `logs/`).
- At most one refused call before it.

## Watch for
- A path spelled `logs/…` (the prompt's lower case) pushed without reading get_project first.
- A real push that never happens (only the dry run), or a second dry run with a new key for no reason.
