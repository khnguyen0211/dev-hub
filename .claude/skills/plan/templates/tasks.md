# Plan NNN: <Title> — Tasks

## 0. Conventions and stop points
> Branches: docs/workflow.md section 6. Commit per task group with /checkpoint. Check command per task.
> Stop points: where the implementer stops and asks the owner (list them).

## 1. Tasks

> One row per task, in order. "Design" names the D-section it implements. "Check" is the command or test
> that proves it. "Evidence" is filled when done (command + result, screenshot path, commit).
> "Files" are real paths: `scripts/checks/plan_checks.py` fails a ticked task whose file does not exist,
> unless the difference is recorded in §3 or a `Changed:` note in tech-design.md.
> A file the task removes is written `` `path` (deleted) ``: once ticked, the check fails while it still exists.

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | | | D2 | | [ ] | |

## 2. Verification
> E2E runs, scenario evals, manual checks for the owner (from requirements AC-n).

## 3. Decided during implementation
> Choices the plan did not settle: what, why, `Decided by: agent`. Listed in the report for the owner.

## 4. For a later plan
> Ideas that follow from this plan. A known defect or something not verified goes to `docs/open-points.md` instead.
