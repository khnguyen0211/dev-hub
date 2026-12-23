---
name: attack
description: Try to break a design, a change or the whole product before users do, with a set of lenses (promises, real input, siblings, life of a thing, people and trust, growth and time, halfway, surroundings, surprise). Use on a plan before it goes to the owner (a small one without a risky path may skip it), in every review of a risky change (the reviewer agent follows it), when a new operation such as delete, move, rename or import touches what already exists, before the first production deploy, and when somebody asks "what did we miss", "tìm lỗi", "audit", "phản biện".
argument-hint: "design <plan folder> | change <base>..HEAD | whole"
---

# Attack

Target: `$ARGUMENTS`. Conformance with the plan is not the question here: assume the plan may be wrong. Find where a real user, a
real file, a second device, a year of use or a retry breaks it. The author of a design is a poor judge of it, so a design or a
risky change is attacked by somebody who did not write it: the `reviewer` agent, or a session that has not seen the reasoning.

## The lenses
First say what kind of thing this is (service, library, device firmware, script, web page, data job …) and choose the **three lenses that
weigh most for it**, with one line why. Those get the depth, the others a short pass. For each lens first write the list it asks for,
then judge every item. The list is the work: an empty list means it was not done. "Thing" is whatever lasts: a record, a file, a
device, a deployment, a message, a published version.

1. **Promises.** Every sentence that promises something: limits, guarantees, "never", descriptions, fallbacks in the risk table,
   comments. Which test or measurement would be red if it were false? None: try it (a probe in a scratch folder, a throwaway
   database) or work it out from the documentation of the tool behind it. A fallback nobody tried is a finding.
2. **Real input.** Who really produces each input (which program, sensor, operating system, language), and what is it like at its
   worst: size, number, encoding, line ends, duplicates, order, late or missing? Units and time zones: which input gives a result
   that is wrong and looks right? Examples the author made up prove only the author's belief. Ask for real samples; never copy
   customer data into the repository.
3. **Siblings.** For each rule (a check, a filter, a key, a limit, a way of counting) every place it must hold: each entry point,
   client, writer and reader, also the callers you cannot see (other teams, older versions, scripts). Name the ones that lack it.
4. **Life of a thing.** Create, change, delete, restore, rename, replace, retry after a lost answer, twice at once. Who still holds a
   copy, a number or a name of it (another device, a note, a cache, an older client), and what does it do next?
5. **People and trust.** Every role; the same person on two devices. Who can write something that somebody else, or an agent, relies
   on to decide? Who can change what we ship (a dependency, a build step, a configuration)? Who cannot use it at all?
6. **Growth and time.** One, a thousand, a hundred thousand; a day, a year. Queries, bytes, memory, disk, wear, expiry, clocks that
   jump. Where does a list stop, and does its reader learn that there is more?
7. **Halfway.** Stop it after each step: power, network, a killed process, a full disk. At that moment, which version of each part is
   running, what remains, and does a second start repair it? For something automated: what did the person who did it by hand
   notice that nobody notices now?
8. **Surroundings.** First install, upgrade, downgrade, another version, missing rights, another machine, no network. Does what is
   reported as changed really take effect (a reload, a restart, a cache)?
9. **Surprise.** What a decision record states or a test pins can still be wrong. For each stated consequence: would the person who
   uses it be surprised or harmed? Then it is a finding for the owner, whatever the tests say.

## By target
| Target | Read | Extra |
|---|---|---|
| `design` | The plan, and the code it touches | Each promise without a proof becomes a row of the plan's table "Promises" and a task. Ask which older promise the new operation breaks: read the newest ADRs and the "Promises" of earlier plans |
| `change` | The diff, then every caller and every other holder of what it changes; decision records last, for the older promises | Old rules against the new operation, not only the new lines |
| `whole` | The code from each entry point inward, part by part | Prove what matters with probes on throwaway data. Clients, scripts and deploy count as much as the core |

## What to keep, what to leave
- A finding needs a scenario that can happen to a user of this product. Style, taste, and a case that its inputs cannot reach are left out.
- Whoever looks for problems always finds some, and fixing all of them grows needless layers. For each fix ask: is it smaller than the
  harm? If not, the finding stays with a sentence why, or becomes an open point.
- Never talk a real finding down: when a scenario was shown, "unlikely" or "by design" does not lower its severity. The owner decides that.
- A gap that was there before and that this change makes common counts as this change's own. A harm that a decision record accepts keeps
  its severity and is marked as a question for the owner.
- Stop after one full pass, and after a second one only on the fixes of blockers. No third pass for small ones.

## Report
`# | severity (blocker / should fix / nit) | place | what goes wrong, as a concrete scenario | shown, read or inferred | fix, or the test
that would have caught it`, most severe first. "Shown" only when it was run. Name the three lenses you chose, and each lens that gave
nothing, with the length of its list. No praise.

## After it
- Fix, or write the finding into `docs/open-points.md`. "Listed, not fixed" anywhere else is forgotten.
- A stated behaviour that harms people goes to the owner as a question with a recommendation.
- Record the review in `docs/reviews.md`, where the project has it (its head says what a row covers).
- A finding a machine could have made becomes a check (`docs/harness.md` section 3).
