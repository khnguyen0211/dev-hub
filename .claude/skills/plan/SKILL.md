---
name: plan
description: Create the next numbered dev-hub plan folder plans/NNN-<slug>/ with requirements.md, tech-design.md and tasks.md from the templates, filled to the clarity bar, self-reviewed, and registered in the roadmap. Use after the ideas are settled with the owner (and the mockup approved for a visible change), or when the owner asks to "lập plan", "viết plan", "planning".
argument-hint: "<slug or title> [plan number if continuing an existing plan]"
---

# Plan

Rules: `docs/workflow.md` sections 1–3. Templates: [requirements](templates/requirements.md),
[tech design](templates/tech-design.md), [tasks](templates/tasks.md).

1. **Gate.** Ideas settled with the owner; for a visible change, the mockup round approved (or the owner's
   waiver quoted). Otherwise do that first.
2. **Number and slug.** Next free three-digit number in `plans/` (never reused); English kebab-case slug.
3. **Read before writing.** `docs/vision.md` (is it in the current phase?), `docs/architecture.md`,
   `docs/security.md`, ADRs that apply, the mockup round, the code the plan changes and the module that does
   the closest thing today. Look up every library version you pin (registry or Context7) and write the date.
4. **Write** the three files from the templates. Delete template hints (lines starting with `>`), keep every
   heading, write "Not applicable" under a heading that does not apply. Status line: `Draft` while writing.
5. **Self-review** (then fix):
   - every design section `D<n>` is covered by at least one task;
   - clarity bar: search both files for "or", "if needed", "e.g.", "maybe", "TBD", "etc." and settle each;
   - contracts: every new or changed MCP tool and endpoint is specified (name, input schema, output shape,
     errors, limits) and marked additive or breaking;
   - security: the impact section answers every threat row of `docs/security.md` that the plan touches;
   - promises: D12 has a row for every limit, guarantee and fallback of the design, each with the proof that would be red if it
     were false. Try the cheap ones now, on a throwaway database or in a scratch folder: a false one changes the design;
   - older rules: a new operation or a changed model names the promises of earlier plans and ADRs it touches;
   - tests: the bar of `docs/conventions.md` per task; e2e and scenario evals named where they apply;
   - stop points: where the implementer must stop and ask the owner;
   - enforcement: every structural rule in D2 (files per module, layers, where code goes) names the check or
     test that enforces it (`scripts/checks/architecture_checks.py`, a test). A rule no check enforces gets a
     task that adds the check, before the code it governs;
   - runtime: every page or header the plan adds is covered by a browser or HTTP check that reads errors
     (console, CSP, status), not only by a build.
   - harness: compare the plan with `CLAUDE.md` (rules, Definition of Done), `docs/workflow.md` and the `.claude/rules/`
     files of the areas it touches. On a conflict keep the better side, change the other one in the same commit, and
     list both in `tasks.md` §3 (owner, 2026-12-23).
6. **Attack.** Somebody who did not write it: the `reviewer` agent with "follow `.claude/skills/attack/SKILL.md`, target design
   plans/NNN-<slug>". Fix the plan, add a `design` row (`plans/NNN-<slug>`) to `docs/reviews.md`. A small plan without a risky path skips this and says so.
7. **Register.** Status `Waiting for approval` in `requirements.md` and the same word in the plan table of
   `docs/roadmap.md`. `python scripts/check.py` green.
8. **Report** (Vietnamese): the folder, a short summary, what the attack changed, the decisions the owner must make, open questions
   last. Implementation starts only after the owner sets `Approved`.
