# Open points

What is known to be wrong and not fixed, and what was built and not verified. One register, because what stands only in a journal or
under a plan is forgotten: nobody reads an old "Not verified" again until it comes back as a defect.
Ideas and features do not belong here; they are in the backlog of `docs/roadmap.md`.

`Due`: `release` (blocks `scripts/to_main.py`), a date (blocks it from that day), `owner <date>` (waits for the owner's decision; every
`to_main.py` shows it, and from that day it blocks until it is asked again), `accepted` (the owner knows and lives with it; the reason
is in the row). A point that is done is deleted; git keeps it, and its number never comes back:

Next number: OP-19

| # | Since | What | What happens if it stays | Due |
|---|---|---|---|---|
| OP-1 | 2026-12-23 | `search` (REST, MCP, web) stops at its limit and does not say so. Shown: 30 files match, 20 come back. Proposed: an added field `truncated` | An agent concludes "it occurs nowhere else" from a cut answer | owner 2027-01-15 |
| OP-2 | 2026-12-23 | Deleting a build empties `build` and `build_revision` of its runs, and the same version can be published again with other files. Shown. Proposed: the run keeps the version, a deleted version stays taken | A failed run no longer says what it tested; two devices hold different files under one version | owner 2027-01-15 |
| OP-3 | 2026-12-23 | `files:move` with one source and two targets answers "another move with the same client_key", and a new key never helps. Shown | A wrong reason sends the caller round in circles; nothing is stored | 2027-01-31 |
| OP-4 | 2026-12-23 | Deletes against work in progress, read and not run: a build deleted while a run uploads for it gives 500 after the whole upload; a pin between the check and the delete is ignored; a move reads "pushes create folders" before it waits for the lock | Rare; a lost upload, or a pinned build is gone | 2027-01-31 |
| OP-5 | 2026-12-23 | After a move the new version names the person who moved it as `pushed_by`, and the answers for an occupied target or a missing source give the advice of a push or a delete. Read | A text looks as if the owner wrote it; the fix cannot be followed | owner 2027-01-15 |
| OP-6 | 2026-12-19 | The automatic rollback of a deploy ran only in a sandbox with a stubbed Docker, never on the VPS | The first bad deploy finds out | owner 2027-01-15 |
| OP-7 | 2026-12-17 | A full disk on the server was never tried | Unknown: refused uploads or a stopped database | 2027-01-31 |
| OP-8 | 2026-12-23 | A refusal sent early through the TLS proxy, and plugin 0.4.1 on a second PC, were not tried | The message of a refused upload can be lost behind the proxy | owner 2027-01-15 |
| OP-9 | 2026-12-23 | A `client_key` counts for the whole project: when two users send different runs with the same key, the second gets 201 and the first one's run, and its own is lost. Shown for runs; read for files and builds. Proposed: the key counts per user, and other content under a used key is refused | Data lost without a word; agents invent keys such as `bench-note-1` | owner 2027-01-15 |
| OP-10 | 2026-12-23 | A member can push `.claude/settings.json`, hooks or `CLAUDE.md` into a project. Shown: the server takes it; read: `devhub pull` writes it. Proposed: the CLI leaves such files out of a pull unless the user names them | Whoever pulls into a repository folder lets a member's hook run on their PC | owner 2027-01-15 |
| OP-11 | 2026-12-23 | An owner's device token, so an agent, can delete builds and runs over REST; deleting a project needs the web session. Read. Proposed: the web session for all three | An agent misled by stored text can erase evidence; only a backup brings it back | owner 2027-01-15 |
| OP-12 | 2026-12-18 | The VPS address stood in earlier versions of `docs/STATE.md` and is in the history of a public repository | Sign-in is by key only, so the risk is limited; make the repository private again, or accept | owner 2027-01-15 |
| OP-13 | 2026-12-18 | `compose.yaml` puts the database password into `DEVHUB_DATABASE_URL` without encoding it | A password with `@` or `/` stops the server from starting; today only the local `.env` has one | 2027-01-31 |
| OP-14 | 2026-12-23 | A deploy that changes only `deploy/Caddyfile` leaves the proxy running with the old rules: the file is mounted, `admin off` means no reload, and the proxy image does not change. Read, not run | A security header or route is reported as deployed and is not live | 2027-01-31 |
| OP-15 | 2026-12-23 | `deploy.yml` has its `concurrency` on the workflow: a run that will be skipped (red `check`) can push a waiting good one out of the queue. Inferred | A checked commit is not deployed until the next green push | 2027-01-31 |
| OP-16 | 2026-12-23 | The manual restore in `deploy/CLAUDE.md` takes no deploy lock and does not say to stop deploys and backups first. Read | A push during a restore starts the server on half the data | 2027-01-31 |
| OP-17 | 2026-12-23 | "Run workflow" on `deploy` after only the `.env` on the VPS changed answers "nothing to deploy" and is green: `ci_deploy.sh` compares commits only. Read | The owner believes a new setting is live; `start.sh` by hand is needed | 2027-01-31 |
| OP-18 | 2026-12-23 | The exported harness was tried in a copy of one real project (Rust and TypeScript, Windows), its hooks also in live Claude Code sessions there. Not in daily work on a real project; not on macOS or Linux, where `python` may be missing and the guard then blocks every call | The first real project finds out | 2027-01-31 |
