# 0021. The agent merges tested develop into main; only the owner pushes, enforced in git

- Status: Accepted (changes one rule of ADR 0016; which tests come before the merge: ADR 0033)
- Date: 2026-12-20
- Decided by: owner ("tôi check out thủ công sang main, merge develop, rồi push … bạn có quyền checkout & merge
  tương tự, tuy nhiên tuyệt đối ko làm phần PUSH, tạo hook block lệnh PUSH … khi dev gì đó trên develop, test ổn,
  OK mọi thứ, hãy checkout qua main, merge vào. rồi báo tôi review"); the enforcement layers by the agent (rule 4).

## Context
ADR 0016 let the agent merge `develop` into `main` only when the owner asked. The owner does the merge by hand
anyway and wants the agent to do it as part of finishing tested work, so the owner only reviews and pushes. The
push is what deploys (`deploy.yml` starts on a push to `main`), so it stays the owner's alone.

Enforcement was weaker than it looked. The `Bash(git push *)` deny rule does not match `git -C . push`; `guard.py`
does, but every hook is off on the owner's PC (`disableAllHooks` in `settings.local.json`, by the owner's wish).

## Decision
- When the work on `develop` is committed and tested (`check.py --full` and `e2e.py` green, no task group half
  done), the agent runs `git checkout main && git merge --ff-only develop` and reports to the owner for review. It
  stays on `main` so the owner can push at once (owner: "merge xong thì ở main luôn"), and runs `git checkout
  develop` before the next work: no commit is ever made on `main`.
- `--ff-only` refuses when `main` has a commit of its own: stop and ask, never force (unchanged).
- The agent never pushes and never adds `--no-verify` to a git command (owner: a note is enough, no extra
  machinery). Layers, strongest first: `.githooks/pre-push` (a git hook, enabled by
  `git config core.hooksPath .githooks`) refuses any push while `CLAUDECODE` is set, whatever the spelling and even
  with the Claude hooks off; the permission deny rules `git push`, `git -C … push`, `git -c … push`; `guard.py`
  where hooks are on. The owner's terminal has no `CLAUDECODE`, so the owner's push passes.

## Consequences
- The owner reviews `main` (`git log origin/main..main`) and pushes `develop` and `main`; CI deploys on the push.
- `git push --no-verify` skips every git hook; only the deny rules and `guard.py` cover that spelling. A script
  that hides the command from them would pass all layers: this stops mistakes, not a determined bypass.
- A new clone must run `git config core.hooksPath .githooks`; `scripts/checks/tests/test_pre_push_hook.py` tests
  the hook itself.
- Undo: a later ADR.
