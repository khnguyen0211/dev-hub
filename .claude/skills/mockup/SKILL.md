---
name: mockup
description: Make or revise a clickable HTML mockup round for a dev-hub screen or flow before planning it (workflow step 3). Creates mockups/NNN-<slug>/round-N/ with static pages on sample data, checks them in a real browser at the agreed sizes in light and dark, and records the round for the owner's review. Use when a change is visible to people (web UI, admin screens) and the owner asks for a mockup, "vẽ mockup", "thiết kế màn hình", or a plan needs one.
argument-hint: "<plan number and slug, e.g. 001-mvp-context-exchange> [what to change in the next round]"
---

# Mockup round

Target: `$ARGUMENTS`. A mockup decides what people see and do; it is not production code.

## Layout
```
mockups/NNN-<slug>/            NNN = the plan it serves
  README.md                    rounds, owner feedback (quoted), status: Draft | Waiting for review | Approved
  round-1/index.html           entry page linking every screen
  round-1/<screen>.html        one file per screen; shared assets in round-1/assets/
  round-1/screenshots/         pictures taken for review; local only, ignored by git, no page may load them
```
A new round never edits an old one: copy to `round-N+1/`, change, record what changed and why.

## Steps
1. **Read** the plan's requirements (or the owner's request), `docs/vision.md` users, `.claude/rules/web.md`,
   and the previous round's feedback in `README.md`.
2. **List the screens and states first** in `README.md`: each screen, its purpose, the user scenario it
   serves, and the states it must show (loading, empty, error, long content, many items, no permission).
3. **Design direction before any page** (owner, round 1 of plan 001: "quá chung chung, không có gì đặc
   biệt, nhìn cực kì AI"). Run the user-level skill `ui-ux-pro-max` (`--design-system` for the product,
   then `--domain style|color|typography` searches) and apply the anti-slop rules of `design-taste-frontend`
   (no violet or indigo default accent, no default shadcn look, no stat strips, no decorative invented
   numbers, sharp radius for developer tools). Write the concept in `README.md` first: the product's own
   metaphor, one **signature element** that only this product would have, palette with its meaning,
   type pairing, density, and what is deliberately avoided. A mockup with no signature element is not ready.
   Show the whole product: the navigation names every area of `docs/vision.md`, later phases visibly marked
   and previewed, so the owner sees where the MVP sits in the vision.
4. **Build** static HTML + CSS (+ small vanilla JS for tabs, dialogs, theme switch). One design system for
   all screens: CSS variables for colour, spacing, type scale, radius; light and dark from the same tokens.
   Build it to look like the stack that will ship it (shadcn/ui on Tailwind): the same component shapes, so
   the mockup can be implemented 1:1. Sample data only (`sample-project`, `dev-pc`, `test-rig-1`,
   `@example.com`, fake ticket keys like `DEMO-142`), realistic in length and volume.
5. **Check in a real browser** (Playwright or Chrome tools): every screen at 1280, 1440 and 1920 px wide, light
   and dark; save screenshots to `screenshots/`; open and look at them. Fix overflow, misalignment, uneven
   spacing, unreadable contrast before showing the owner.
6. **Record** in `README.md`: round number, screens, the decisions the design makes (and which are open for
   the owner), status `Waiting for review`.
7. **Report** (Vietnamese): the path of `round-N/index.html`, what each screen shows, the questions for the
   owner. The owner approves a round by saying so; then set status `Approved` and link it from the plan.
