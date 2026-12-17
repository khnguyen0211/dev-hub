# 2026-12-17 14:20 · Sign-in page redesign (mockup round 5 → React)

## Context
Owner: "thiết kế lại page login cho đẹp và bắt mắt hơn tí, hiện tịa nhìn basic và thô sơ quá, nhớ follow vibe &
theme project, đừng để xảy tình trạng mỗi page 1 style". Round 5 drawn, then approved: "mockup khá đẹp và đúng
expect rồi đó … default của các ngôn ngữ là EN, và default theme là SYSTEM … tôi approve mockup, update code
REACT trực tiếp đi".

## Done
- Mockup `mockups/001-mvp-context-exchange/round-5/login.html` (Approved): relay stage + owner form, round 4
  tokens and components only; decisions L1–L8 in the mockups README.
- Web `web/src/features/auth/`: `login-page.tsx` (layout, flow), `relay-illustration.tsx` (stage, sample names,
  labelled illustration), `password-field.tsx` (reveal, Caps Lock), `login-error-text.ts` (Vietnamese for the
  codes `unauthenticated` and `rate_limited`, else the server's message). `styles/login.css`, all `login-`.
- Shared: `components/layout/BrandMark.tsx`, `PreferenceControls.tsx` (rail and sign-in); `useReady`
  (`/api/ready`) in `api/use-session.ts`.
- Defaults: English and the system theme (already the stored-value fallback); now painted before the first
  render (`applyStoredTheme` in `main.tsx`; `index.html` no longer forces `data-theme="light"`), `<html lang>`
  follows the language.
- S11 takes a `login` screenshot and checks the ready chip; labels matched exactly.
- Scripts: `Invoke-Native` in `scripts/shared/review-common.ps1`. `scripts/stg/start.ps1` failed with
  "Start failed: devhub-server:0.1.0 Built" whenever its output was redirected: Windows PowerShell 5.1 under
  `$ErrorActionPreference = "Stop"` turns each stderr line of docker compose into a terminating error. Native
  calls in `scripts/dev` and `scripts/stg` are now judged by their exit code only.

## Review (reviewer subagent)
No blockers; fixed: the three native calls left bare (`docker compose ps`, `npm ci`, seeding), stop and reset
now under `Invoke-Guarded` (they died silently when hidden), flow tests that run `onSuccess` / `onError`
(proved: removing `setPassword("")` or `navigate(from)` fails them), one reveal label + `aria-pressed`, the
mockup differences recorded in tasks.md §3, `resolveTheme` shared, and a `Canvas` fallback so the page before
`main.tsx` runs follows the system scheme. Open: the "five minutes" wait is fixed text on both server and web.

## Evidence
- `npx vitest run src/features/auth`: 10 passed (redirect to `from`, password cleared on 401 only, wrong
  password, rate limit, busy, reveal, Caps Lock, not ready, error text, defaults).
- Scripts: all `.ps1` parse in Windows PowerShell 5.1; `stg/stop.ps1 *> log` and `stg/start.ps1 2>&1 | …` both
  exit 0 with the stack healthy (`/api/ready` ready).
- `python scripts/check.py --full`: GREEN. `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py --down`: GREEN S1–S12,
  `test-output/s11/{light,dark}-login.png` looked at (dark = system theme in a dark browser).
- Staging :8088 rebuilt with redirected output: exit 0. Browser: empty storage → system + EN; real 401 →
  "Email hoặc mật khẩu không đúng." in VI, field cleared, focused, `aria-invalid`; 390 and 1440 no sideways
  scroll; the only console error is the browser's own log line for that 401.

## Not verified
- Reduced motion emulated in a browser (the CSS rule exists; packets rest at their middle by construction).
- The rate-limit message against the real server (unit test only; it needs five failed sign-ins).
- The `Canvas` pre-render fallback on a slow load (not observable without throttling); dev scripts not run.

## Next
Owner review of the page; then the deploy steps in docs/STATE.md.
