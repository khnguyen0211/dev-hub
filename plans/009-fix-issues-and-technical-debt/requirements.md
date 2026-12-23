**Status:** Waiting for owner check — 2026-12-23 — approved by the owner the same day with every recommendation of §9; open: the three pushes, AC-9 on production, AC-10

# Plan 009: Fix the known issues and technical debt, with a safety net — Requirements

Phase 1 (`docs/vision.md`). The first version runs in production and people rely on it. A full read of the code, with
probe tests on a throwaway database, found defects that lose data, mislead an agent or hide records. They are fixed
before any new feature.

## 1. Request

Owner, 2026-12-23:
- "các nợ kĩ thuật, issues, chắc chắn sẽ cần fix thật bài bản, tạo plan đầy đủ các thành phần, dựng test case để sure
  rằng khi implement một lượng lớn fix và enhancemnet, ko ảnh hưởng production."
- "giờ ưu tiên lập bộ plan hoàn thiện, chuẩn chỉnh, để giải quyết trước các issues và nợ kĩ thuật đã / đừng quên
  gitflow, develop chính, sau khi mọi test pass, merge và push vào main, đây cũng là nơi cicd chạy, deploy lại / ngoài
  test logic, function, là điều bắt buộc. cần test UI xem có bị vỡ, break ở đâu ko ? / lập một bộ plan hoàn thiện,
  chuẩn chỉnh, càng detail càng tốt, sẽ giúp cho agent ko bị lạc"
- New feature ideas: "ok các idea này cứ để sau đi". None is in this plan.
- Approval: "hoành thành chuẩn chỉnh plan, thì bắt đầu implement e2e luôn giúp tôi. sáng mai tôi sẽ review output cuối cùng
  […] hoàn thành plan thì move sang implement luôn, nên sẽ ko review hay approve từng ý nhỏ, mà chỉ xem output tổng thể
  cuối cùng". And before it: "double check lại thêm 1 lần nữa với harness của dự án […] cái nào tốt hơn, thì giữ, đồng thời
  update luôn cho bên còn lại" (result: `tasks.md` §3, P1 to P11).

### The issues

"Shown" = reproduced by a test on 2026-12-22/23. "Read" = seen in the code, not run; its task starts with a test that
must fail first. When that test passes on today's code, the issue does not exist: stop that task and record it in
`tasks.md` §3.

| # | Severity | Issue | Evidence | Fixed by |
|---|---|---|---|---|
| I1 | High | Pushing a text file with many different words (1.9 MB of hashes) answers 500; the search vector passes PostgreSQL's 1 MB limit | Shown | FR-1 |
| I2 | High | The number of a deleted newest run is given to the next run, so `#7` in a note can mean two runs | Shown | FR-2 |
| I3 | High | `devhub push` puts back files an owner deleted or moved on the server | Read | FR-7 |
| I4 | High | A member can write a folder's description, and agents are told to file by "the owners' description": a way to steer another user's agent | Read | FR-4 |
| I5 | Medium | A run read from another device of the same user stays "not pulled" | Shown | FR-3 |
| I6 | Medium | Error lines: `[error]`, `Error:`, `FAILED`, `NullReferenceException` are missed; `0 ERROR found` is counted | Shown | FR-5 |
| I7 | Medium | Logs in the Windows ANSI code page and in UTF-16 without a BOM are "binary": not readable, not counted | Shown | FR-6 |
| I8 | Medium | A search for `"an exact phrase"` shows lines that hold only `an` | Shown | FR-10 |
| I9 | Low | Lines are counted in one way and cut in another, so the end of a file with form feeds cannot be read | Read | FR-9 |
| I10 | Medium | A lost answer makes `push-run` store the run twice when the user repeats the command | Read | FR-8 |
| I11 | Medium | `publish-build` and `push-run` send files with secret-looking names without a word | Read | FR-8 |
| I12 | Medium | A build version that exists is refused only after the whole upload (up to 4 GB) | Read | FR-8 |
| I13 | Medium | Listing files reads every file's full text and search vector from the database | Shown | FR-12 |
| I14 | Medium | One query per row in builds, runs and overview; `get_project` computes every project's summary; `build_count` stops at 200 | Read | FR-12 |
| I15 | Medium | MCP `list_runs` sends all files and details of every run (9 runs passed 20,000 characters); agents cannot reach builds older than the newest 50 | Shown | FR-13 |
| I16 | Medium | The web loads the first page only (100 runs, 100 builds, 200 activities, 1000 files, 50 revisions) and does not say that more exists | Read | FR-14 |
| I17 | Low | The log line of a database conflict loses the SQLSTATE and the constraint | Shown | FR-11 |
| I18 | Low | `docs/security.md`, `CLAUDE.md`, the workflow comments and one code comment state things that are not so | Read | FR-15 |
| I19 | Medium | `check.py` runs everything in sequence: over 280 s on the owner's PC, so it is tempting to skip | Shown | FR-16 |
| I20 | Medium | No automatic check of the layout: a broken page is found by the owner's eyes | Read | FR-17 |

## 2. Goals

1. No accepted push fails with a 500, no record changes identity, no deleted file comes back by itself.
2. What an agent reads (errors counted, search hits, lists) is right, complete or says that more exists.
3. Every fix ships with tests that failed before it, and a net shows that everything else answers as before.
4. Every page is checked for a broken layout automatically: sizes, languages, themes, empty, long and large data.
5. Production is updated in three small releases, each tested, each with a known way back.

## 3. Users and scenarios

An is an owner on `dev-pc`; Binh is a member on `test-rig-1`. All data is sample data.

| # | Scenario |
|---|---|
| S20 | An pushes a 1.9 MB log full of hashes: it is stored and searchable. Binh pushes run 1, An deletes it, Binh pushes again: it is run 2. An reads run 2 from a second device of Binh's account: that device is listed under "Pulled by" |
| S21 | An deletes `notes/old.md` on the web. Binh's folder still has it; `devhub push` leaves it out and says why; `devhub pull --prune` removes the local copy. Binh pushes a run with `credentials.txt`: refused with the way to allow it. An publishes version 1.0.0 twice: the same files are answered as already published, other files are refused before any byte of them is sent |
| S22 | A project holds 130 runs, 130 builds and 1,100 files. An sees 100 runs with "Load older runs", loads the rest, and every file is in the tree |
| S23 | An agent looks for the run that failed: it lists runs in brief, asks `list_runs` for that one, reads its log |
| S24 | Binh adds a folder without a description; with a description it is refused and the fix says who can write it |
| S25 | A reader opens every page at 390, 768, 1280 and 1920 px, in English and Vietnamese, light and dark: nothing overflows, overlaps or is cut |

## 4. Functional requirements

**Release 1: records and trust**
- **FR-1** (S20) A text file up to `text_max_bytes` is always stored. When its words do not fit PostgreSQL's limit, the
  search covers as much of its start as fits (1,000,000 characters, else half of it, and so on).
- **FR-2** (S20) A run number is given once per project and never again, also after deletes. Existing projects continue
  after the highest number ever used, as far as runs and activity show it.
- **FR-3** (S20) A run is pulled when a device other than the one that pushed it reads one of its files, whoever owns
  that device.
- **FR-4** (S24) Only an owner writes a folder's description. A member who creates a folder with a description is
  refused (`description_needs_owner`); without one it works as today.

**Release 2: text, logs and the CLI**
- **FR-5** One rule says what an error line is, in the server and in the web, proven by one shared list of examples.
- **FR-6** Text in the ANSI code page (Windows-1252) and UTF-16 without a BOM is text, for files stored from now on.
- **FR-7** (S21) `devhub push` never sends a file that this folder once had in sync and that the server no longer has;
  it lists such files. `--restore` sends them. `devhub pull` lists local files that left the server; `--prune` deletes
  those that did not change here.
- **FR-8** (S21) `push-run`, `publish-build` and `push` try again after a lost connection without storing twice, also
  when the user repeats the command; secret-looking file names are refused before sending
  (`--allow-secret-name NAME`); an existing version is found before the upload.
- **FR-9** Lines are counted and cut by one rule; every line of a readable file can be reached.
- **FR-10** A search hit shows lines that hold the phrase or the whole words asked for, best lines first.
- **FR-11** A log line of a database conflict carries the SQLSTATE, the constraint and whether it was handled.

**Release 3: speed, contracts, web, docs**
- **FR-12** The number of database statements of a list does not grow with its rows; a list never reads file texts.
  Counts are counted by the database.
- **FR-13** (S23) MCP: `list_runs` with `detail: "brief"` and with `run` for one run; `list_builds` with `version` and
  `before`. No new tool. Nothing that exists changes its default answer.
- **FR-14** (S22) Runs, builds and activity have a "Load older" button; the file tree and the revision list load all
  pages up to a stated limit and say when it is reached.
- **FR-15** The documents and comments of I18 state what is so.

**Safety net (first, used by all releases)**
- **FR-16** `check.py` runs its server, web and other steps side by side, prints them in the same order, and
  `--jobs 1` restores the sequence.
- **FR-17** (S25) An automatic layout check covers every page, state, size and language; a pixel comparison with the
  pages before the change shows every unintended difference.
- **FR-18** A rehearsal upgrades a stack that runs today's production code and data to the new code, compares every
  answer, runs today's CLI against the new server, and goes back.
- **FR-19** Golden answers of the REST API show any change of an existing answer.

## 5. Non-functional requirements

- **Compatibility.** CLI 0.2.0 to 0.3.2 and open web tabs keep working against the new server, with one intended
  exception: a member's `mkdir --description` (FR-4). CLI 0.4.0 works with server 0.2.0 and newer. No field, tool or endpoint is removed or renamed.
- **Data.** Migration 0006 adds and recomputes; it deletes nothing. It can be undone without losing data.
- **Downtime.** The migration of release 1 stops the server while it recomputes the search column: measured 8 s for
  22 MB of text on the owner's PC. Stop point when production holds more than 50 MB of text.
- **Speed.** The new error rule is not slower than today's on an ordinary log (measured 2026-12-23: 0.52 s against
  1.31 s for 300,000 lines).
- **Check time.** `check.py` on the owner's PC takes at most 60 % of its sequential time, measured in T2.
- **Security.** `docs/security.md`; no new secret, port, service or runtime dependency.

## 6. Out of scope

| Not here | Where |
|---|---|
| Deleting old data: a retention job, blob garbage collection | Backlog. It deletes customer data, so the owner sets the rules first. The documents stop promising it (FR-15) |
| Password change and reset, deactivating a user, scopes of device tokens | Backlog, phases 2 and 3 |
| Search beyond the first 1,000,000 characters of a file; reading project text over 2 MB | `tasks.md` §4 |
| Counting errors again or re-reading the kind of files stored before release 2 | `tasks.md` §4: the count is a measure made at push time |
| A scan of file contents for secrets | Backlog |
| Splitting the web bundle | Backlog: an open tab would ask for files that a deploy removed; it needs its own design (D10.12) |
| What the MCP instructions say when the CLI is missing | Backlog, not approved |
| New features (test requests, ticket context, inbox, flight recorder) | Parked by the owner, 2026-12-23 |

## 7. Mockup

None. The only visible additions are one "Load older" button, built from the existing `Button`, under three lists, and
one-line notes built from `Note`. The owner is asked to waive the mockup for these (§9.5); screenshots of them are part
of the evidence.

## 8. Acceptance criteria

| # | Criterion | Verified by |
|---|---|---|
| AC-1 | S20 passes; `test_a_text_with_many_words_is_stored_and_found` and `test_run_numbers_are_never_reused` failed before the fix and pass after it | integration tests, `e2e.py` |
| AC-2 | S21 passes with the real CLI | plugin unit tests, `e2e.py` |
| AC-3 | S22 passes in the browser | `web/e2e/s22-paging.spec.ts` |
| AC-4 | S23: both existing evals and the new one pass | `/scenario-eval`, transcripts named in `tasks.md` |
| AC-5 | S24 passes | integration test, `e2e.py` |
| AC-6 | S25: the layout check is green with an empty list of known defects; screenshots looked at | `npm run e2e:ui`, screenshots in `test-output/ui/` |
| AC-7 | Before each release the rehearsal is green from the commit production runs to the new one, there and back, with CLI 0.3.2 (commit `13f6b32`) | `scripts/upgrade_rehearsal.py` |
| AC-8 | No golden answer changed except where §4 says so; each changed line is explained in `tasks.md` | `test_golden_answers.py`, `git diff` |
| AC-9 | Each release: `check.py --full`, `e2e.py`, reviewer, CI, deploy and `smoke_prod.py --commit` green | commands and CI runs named in `tasks.md` |
| AC-10 | The owner uses production for one working day after release 3 without a regression | owner |

## 9. Decisions of the owner

Approved on 2026-12-23 with every recommendation below (§1). 6 and 8 keep a step that is the owner's own.

1. **Run numbers are never reused** (changes one line of ADR 0020, "deleting the newest run frees its number").
   Recommended: yes. Otherwise notes and reports that name a run can point at another one.
2. **Only owners write folder descriptions** (a member's `devhub mkdir --description` is then refused).
   Recommended: yes. The other way, showing agents who wrote each description, leaves the judgement to the agent.
3. **ANSI and UTF-16 without a BOM become text** (changes decision D10.5 of plan 005). Recommended: yes. Cost: such text
   in another code page shows some wrong accented letters; 1 of 5,794 Windows binaries tried was taken for text.
4. **Contract additions** (all additive, D4): REST `before` on builds and revisions; MCP `run`, `detail`,
   `file_count`, `version`, `before`; two sentences in the MCP instructions. Recommended: yes.
5. **No mockup** for the "Load older" button and the notes (§7). Recommended: waive it.
6. **Three releases, and who pushes.** The request says "merge và push vào main". Today ADR 0021 lets the agent merge
   and only the owner push, enforced by a git hook and a deny rule. Recommended: keep it. A push deploys production,
   and there are only three. The owner is away during the work, so the three releases are three commits on `main`, each
   tested; the owner pushes them one at a time (`tasks.md` §2).
7. **Secret-looking names are refused by the CLI for builds and runs**, with `--allow-secret-name`. Recommended: yes; a
   warning alone is not seen by an agent that already sent the file.
8. **A read-only look at production before release 1** (two `select`s, D8.4): the owner runs it before the first push, or
   approves the agent to run it over SSH in the prompt.
