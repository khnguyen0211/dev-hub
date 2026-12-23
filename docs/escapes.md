# Escapes

A defect found after the step that made it was closed got past every gate. Each one gets a row: where it was born, which gate should
have seen it, why it did not, and what sees that kind of defect now. The point is the gate, not the defect (`docs/harness.md` §3).

## How they got through

| Class | What happened | Issues | What sees it now |
|---|---|---|---|
| A. A promise nobody tried | A limit, fallback or guarantee was written, sounded right and was false | I1, I10, I18 | Lens "Promises"; the table "Promises" of a plan (checked); proof before approval when a probe is cheap |
| B. Made-up examples | The author's own three examples passed; real logs, encodings and phrases look different | I6, I7, I8, I9 | Lens "Real input"; the test bar in `docs/workflow.md` section 4 (samples as the real program writes them) |
| C. One row is not a list | Tests, e2e and the web used a handful of rows; a cut list looks like a whole one | I13, I14, I15, I16 | `contract_checks.py`; the statement count test and S22 (plan 009); lens "Growth and time" |
| D. New operation, old rule | Delete and move came later, by an ADR without a plan or a review, and broke "newest + 1" and the CLI's idea of what the server has. One test even fixed the wrong behaviour in place | I2, I3 | `to_main.py` refuses a risky commit without a review; lenses "Life of a thing" and "Surprise" |
| E. A rule in one place only | Correct in one client, one entry point or one actor model, missing in the next | I5, I11, I12, I17 | Lens "Siblings" |
| F. Who wrote what the agent obeys | Stored text was wrapped, folder descriptions were taken as the owner's words | I4 | Lens "People and trust" |
| G. Known and forgotten | "Not verified" and "listed, not fixed" stood in journals and task notes; "deeper suites are their own plan" had no plan | I19, I20, part of I7 and I16 | `docs/open-points.md` with a due date; the sentence is gone from the workflow |

Behind all of them: the design was judged by its author, the reviewer was asked "is it built as decided?", and the rules of `CLAUDE.md` were mostly about form.
Nobody was asked to break it. The first time somebody was (plan 009, a full read with probes), one session found these 20, and the next one more.

## What was tried (2026-12-23)

The old commit, the same model, one fresh agent each, no access to anything later. One run each, so a hint, not a statistic.

| Replayed | With the old method | With the seven lenses |
|---|---|---|
| The delete and move change (`cfd7a7f`, had no review) | 15 findings; not I2 ("recorded in the ADR"), not I3 | 17 findings; I2 first, as a blocker; I3 third |
| The design of plan 001 (`d5126c4`, was reviewed by its author only) | I1, I7; parts of I4, I5 | I1, I6, I7, I10; parts of I4, I5, I16 |
| The delete and move change again, with the finished `reviewer` (lenses, then conformance) | | 16 findings; I3 first, I2 second, both blockers |
| The first deploy scripts (`be19676`, shell and CI; 8 defects found later, ADR 0018) | | 6 of 8, one of them in part; missed: commit ids compared in their short form, old images piling up |
| With the nine lenses of ADR 0029: `cfd7a7f` | | 17 findings; I2 first, I3 second, both blockers |
| With the nine lenses of ADR 0029: `be19676` | | The same 6 of 8, the lost backup as the blocker, and OP-14, OP-15 and OP-16 again; the same two missed |
| The contracts and the web of `13f6b32`, by `contract_checks.py` | no such check | I16 in 4 hooks; 2 lists without a way on (I13 to I15 next to them) |

- An independent reader matters more than the method at the design stage: even the old checklist found I1 there.
- The lenses were written by somebody who knew I1 to I20. What speaks for them beyond that: they also led to defects nobody knew. Shown on
  today's code: OP-1 (by the check), OP-2, OP-3, OP-9 and the server half of OP-10 (`docs/open-points.md`). OP-3 and OP-4 the old method saw too.
- The gate itself was attacked before it was committed: 17 findings, two blockers (sign-in code missing from the risky paths, a hook that
  still named the old way to `main`), all fixed.
- Not caught by any replay: I8, I9, I11, I12, I17. They need the code or a real file, so `attack whole` before a first production deploy.

## Register

| Found | Issue | Born in | Gate that should have seen it | Class |
|---|---|---|---|---|
| 2026-12-23 | I1 | `5c69ab5`, plan 001 D11 | Design review | A |
| 2026-12-23 | I2, I3 | `cfd7a7f`, ADR 0020 | Review of the change | D |
| 2026-12-23 | I4 | plan 001 D4.2 | Design review | F |
| 2026-12-23 | I5 | plan 003 D5.8 (actor model changed) | Design review | E |
| 2026-12-23 | I6, I7, I8, I9 | `5c69ab5` | Tests with real input | B |
| 2026-12-23 | I10, I11, I12 | `079ed10` | Review of the client; end-to-end retry | A, E |
| 2026-12-23 | I13, I14, I15, I16 | `5c69ab5`, `88d736b` | Tests with more than one page | C |
| 2026-12-23 | I17 | `5c69ab5` | Review of the change | E |
| 2026-12-23 | I18 | `cdc5e2e` and later | Documents checked against the code | A |
| 2026-12-23 | I19 | grew with every step added to `check.py` | Nobody measured it | G |
| 2026-12-23 | I20 | "narrow widths" not verified, journal of 2026-12-17 11:17 | A register of open points | G |
| 2026-12-23 | OP-1 to OP-5, OP-9 to OP-11 | plan 001, ADR 0020 | Design review, review of the change | A, C, D, F |
| 2026-12-23 | The exported harness is red, or writes a document twice, in a project with a past (23 findings, three of them blockers) | `a3e007e`, ADR 0029 | A trial in a copy of a real project; a review with 24 sample projects | B |
| 2026-12-23 | A missing file under `/assets/` answered 200 with the page of the app and "keep for a year" | `1b6a1f8`, plan 001 G7 | Review of the change (plan 011), S25 since | A |
