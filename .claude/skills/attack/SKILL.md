---
name: attack
description: Try to break a design, a change or the whole product before users do, with seven lenses (promises, real input, siblings, life of a record, people and trust, growth, surprise). Use on a plan before it goes to the owner (a small one without a risky path may skip it), in every review of a risky change (the reviewer agent follows it), when a new operation such as delete, move, rename or import touches existing records, before the first production deploy, and when somebody asks "what did we miss", "tìm lỗi", "audit", "phản biện".
argument-hint: "design <plan folder> | change <base>..HEAD | whole"
---

# Attack

Target: `$ARGUMENTS`. Conformance with the plan is not the question here: assume the plan may be wrong. Find where a real user, a
real file, a second device, a year of data or a retry breaks it. The author of a design is a poor judge of it, so a design or a
risky change is attacked by somebody who did not write it: the `reviewer` agent, or a session that has not seen the reasoning.

## The seven lenses
For each lens first write the list it asks for, then judge every item. The list is the work: an empty list means it was not done.

1. **Promises.** Every sentence that promises something: limits, guarantees, "never", tool and argument descriptions, fallbacks in
   the risk table, comments. Which test or measurement would be red if it were false? None: try it (a probe in a scratch folder or on
   a throwaway database) or work it out from the documentation of the tool behind it. A fallback nobody tried is a finding.
2. **Real input.** Who really produces each input (which program, operating system, language), and what does it look like at its
   worst: size, number, encoding, line ends, duplicates, order? Compare with the examples in the tests: examples the author made up
   prove only the author's belief. Ask for real samples; never copy customer data into the repository.
3. **Siblings.** For each rule (a check, a filter, a key, a limit, a way of counting) every place it must hold: each entry point,
   each client, each writer, each reader. Name the ones that lack it or do it their own way.
4. **Life of a record.** Create, change, delete, restore, rename, retry after a lost answer, twice at once. Who still holds a copy, a
   number or a name of it (another device, a note, a cache, an older client), and what does it do next?
5. **People and trust.** Every role; the same person on two devices; a member against an owner. Who can write something that
   somebody else, or an agent, relies on to decide?
6. **Growth.** One row, a thousand, a hundred thousand: number of queries, bytes read, size of the answer for its reader. Where does
   a list stop, and does the reader learn that there is more?
7. **Surprise.** What a decision record states or a test pins can still be wrong. For each stated consequence: would the person who
   uses it be surprised or harmed? Then it is a finding for the owner, whatever the tests say.

## By target
| Target | Read | Extra |
|---|---|---|
| `design` | The plan, and the code it touches | Each promise without a proof becomes a row of the plan's table "Promises" and a task. Ask which older promise the new operation breaks: read the newest ADRs and the "Promises" of earlier plans |
| `change` | The diff, then every caller and every other holder of what it changes | Old rules against the new operation, not only the new lines |
| `whole` | The code from each entry point inward, part by part | Prove what matters with probes on a throwaway database. The clients and the web count as much as the server |

## Report
`# | severity (blocker / should fix / nit) | place | what goes wrong, as a concrete scenario | shown, read or inferred | fix, or the test
that would have caught it`, most severe first. "Shown" only when it was run. Name each lens that gave nothing, with the length of its
list. No praise.

## After it
- Fix, or write the finding into `docs/open-points.md`. "Listed, not fixed" anywhere else is forgotten.
- A stated behaviour that harms people goes to the owner as a question with a recommendation.
- Record the review in `docs/reviews.md` (its head says what a row covers).
- A finding a machine could have made becomes a check (`docs/harness.md` section 3).
