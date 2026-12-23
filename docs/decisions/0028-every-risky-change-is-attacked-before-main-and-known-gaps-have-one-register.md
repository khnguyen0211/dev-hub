# 0028. Every risky change is attacked before main, and known gaps have one register

- Status: Accepted
- Date: 2026-12-23
- Decided by: owner asked for it ("điều tra, xác định issues và enhance cho harness", not rigid, to be reused in other projects); the design by
  the agent under rule 4

## Context
Plan 009 fixed 20 defects that had passed every gate since the MVP. `docs/escapes.md` traces each one: the gates asked about form and
about "built as decided", the design was judged only by its author, a change without a plan had no review at all, tests used a handful of
made-up rows, and what was known to be unverified stood in journals nobody read again. A replay on old commits showed that an independent
reader with other questions finds the worst of them in two minutes.

## Decision
1. **One method to break things**, the skill `/attack`: seven lenses, for a design, a change or the whole product. The `reviewer` agent
   uses it before it compares with the plan.
2. **The need follows from the risk, not from the size** (`docs/workflow.md` §1): `.claude/harness.json` names the risky paths.
3. **`scripts/to_main.py` is the way to `main`.** It refuses while a risky commit is covered by no row of `docs/reviews.md` or a point of
   `docs/open-points.md` is due. A `waived` row with its reason is allowed: the gate asks for a decision, not for a ritual.
4. **Promises are proven**: a plan from 010 on lists its limits, guarantees and fallbacks with their proof; `check.py` checks it.
5. **A cut list is found by machine**: `scripts/checks/contract_checks.py`.
6. **Defects that got through teach the harness**: `docs/escapes.md`, one row each, about the gate.

## Consequences
- A risky change costs one more agent run (about 2 to 4 minutes, 120,000 to 170,000 tokens in the replay). Other changes cost nothing more.
- The gate is a script, not a lock: a direct `git merge` still works. The rule, the hook text and the workflow name the script only.
- The gate knows paths, not meaning: a dangerous change outside the risky paths passes. When that happens, the path is added.
- A row in `docs/reviews.md` is written by the agent, so the gate stops forgetting, not cheating.
- Nothing here promises that no defect gets through. The register of escapes shows whether fewer do.
- CI does not run the gate: it needs the history, and a push to `main` deploys. Moving it there is the owner's call.

## Alternatives considered
- More rules in `CLAUDE.md`: thirteen rules were there and did not help; each costs context in every session.
- A review for every commit: most commits are harmless, and a gate that is always in the way is skipped.
- A second reviewer agent for attacks: two reports to join; one agent with two parts, attack first.
- Counting coverage: most faulty lines here ran in a test (the search, the run number, the error rule); the tests asked the wrong question.
