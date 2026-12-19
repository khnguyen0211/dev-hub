# 0009. Work on branches from develop; develop merges into main; nobody works on develop or main

- Status: Superseded by 0016
- Date: 2026-12-17
- Decided by: owner ("từ develop, checkout ra các feature để dev; dev trên nhánh feat xong, merge vào develop;
  từ develop merge lại vào main; ko dev trực tiếp trên develop hay main")

## Context
Until now each plan had its own branch (`plan/NNN-<slug>`), the next plan branched from the previous one, and
`main` held only the harness commit; plan 002 was 48 commits ahead of `main`. On 2026-12-17 the owner had plans
001 and 002 merged into `main` (merge commits, `--no-ff`) and `develop` created from `main`. The first VPS
deploy is next, so `main` should be the code that runs in production.

## Decision
- `main`: what is deployed (or ready to deploy). It changes only by merging `develop`.
- `develop`: the integration branch, created from `main`. It changes only by merging a work branch.
- Work branches start from the current `develop`, one per piece of work:
  - `plan/NNN-<slug>` for the work of a plan (unchanged name, used by the plan skill and the state);
  - `feat/<slug>`, `fix/<slug>` for work outside a plan (harness changes, small fixes, docs).
- Merges use `--no-ff`, so each work branch stays visible as one merge commit.
- No commit is made directly on `develop` or `main`, by the owner or by an agent.
- The agent never pushes (rule 12); it merges only when the owner asks for that merge.

## Consequences
- `main` stays deployable; `develop` collects finished work before a release.
- Every change, a one-line docs fix too, needs a branch and two merges to reach `main`.
- A work branch that lives long drifts from `develop`: merge `develop` into it (never rebase, rule 12).
- Undo: a later ADR; the branches themselves need no change.

## Alternatives considered
- Trunk-based (work branches straight into `main`): simpler for one developer, but no place to collect
  several finished pieces before a deploy; the owner chose the develop branch.
- Plans chained on each other's branches (the earlier way): `main` fell 48 commits behind and nothing said
  which code was deployable.
