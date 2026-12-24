# Reviews

Who tried to break what. `scripts/to_main.py` refuses while a commit that touches a risky path (`.claude/harness.json` `risky`) is
covered by no row. Newest last.

What a row covers, by its kind:

- `whole`, `<commit>`: the product up to that commit, part by part.
- `change`, `<base>..<last>`: somebody who did not write it read that range. Commit on `develop` first, then review the range.
- `waived`, `<base>..<last>`: not reviewed, with the reason. The usual one: small fixes of the findings of the row before, each with a
  test. The fix of a blocker is reviewed again.
- `design`, `plans/<folder>`: a plan before it was approved; its code still needs a row.

| Date | Covers | Kind | By | Found |
|---|---|---|---|---|
| 2026-12-23 | `13f6b32` | whole | the agent that wrote plan 009, in a new session | I1 to I20 (`plans/009-fix-issues-and-technical-debt/requirements.md`) |
| 2026-12-23 | `13f6b32..9c35182` | change | `reviewer` on release 1 | All fixed (`tasks.md` §3, G1 review) |
| 2026-12-23 | `9c35182..69ee1f3` | change | `reviewer`, three passes on release 2 | 13, then 6, then no blocker (`tasks.md` §3, T22) |
| 2026-12-23 | `69ee1f3..f43e1ab` | waived | the agent that wrote it | Fixes of the third pass, each with a test, and the version numbers |
| 2026-12-23 | `f43e1ab..2fd329e` | change | `reviewer`: G4 and G5 (T27), then release 3 (T35) | No broken path; 9 findings on release 3, 8 fixed, 1 measured |
| 2026-12-23 | `2fd329e..c0409a7` | waived | the agent that wrote it | Documents, and the fixes of the 9 findings: three tests that failed before; not read again by anybody |
| 2026-12-23 | `1974d58..a3e007e` | change | `reviewer`, three passes, the last one over the whole range | ADR 0028: 17, then 14, all fixed; ADR 0029: no blocker, 16 |
| 2026-12-23 | `a3e007e..5be8193` | waived | the agent that wrote it | The fixes of those 16, none a blocker; each with a test, and 87 deliberate errors in the gate are all seen. Not read again by anybody |
| 2026-12-23 | `a3e007e..8e4020a` | change | `reviewer`, three passes, 40 sample projects | 3 blockers and 20 more in the export and the checks, then 9 that the fixes opened or left; the last pass found nothing. Replaces the `waived` row above |
| 2026-12-23 | `plans/011-landing-page` | design | a new session that had not written the plan, with a trial build | 6, one of them a blocker (hidden text when a script or a shader fails); all settled (`tasks.md` §3) |
| 2026-12-23 | `ad13c5a..175569d` | change | `reviewer` on the landing page | No blocker, 9; all settled (`plans/011-landing-page/tasks.md` §3) |
| 2026-12-23 | `175569d..faabcaf` | change | `reviewer`, two passes: ADR 0030 to 0032 and the landing fixes | 1 blocker (a pulled folder that git takes for a repository) and 6, then no blocker and 7 on the fixes; two of the first kept on purpose (ADR 0030) |
| 2026-12-23 | `faabcaf..c9ac9e4` | waived | the agent that wrote it | The fixes of the 7 points of the second pass, none a blocker, each with a test; not read again by anybody |
| 2026-12-24 | `947f357..f02ad1d` | change | `reviewer`, two passes: ADR 0033, `check.py --changed` | 1 blocker (the plugin reaches users without a deploy) and 9, then no blocker and 5 on the fixes |
| 2026-12-24 | `f02ad1d..3c9025f` | waived | the agent that wrote it | The fixes of the 5 points of the second pass, none a blocker, each with a test or a changed path; not read again by anybody |
| 2026-12-25 | `0f5a382..ed2c6c1` | change | an independent agent with the `reviewer` instructions, one pass: ADR 0034 | No blocker; the developer guide and an unused function (fixed), two small points (OP-21, OP-22) |
