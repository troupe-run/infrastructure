# Proposal

## Why

Two faults in the guard's commit path, both seen on 2026-12-07 on troupe #650:

- **#535:** an override is stored in the repository's shared git directory (`<main checkout>/.git/troupe-guard/`),
  so every worktree sees it. The owner granted a `commit-checks` override for #650's worktree. The next commit in
  *another* worktree (#652's `question-timeouts`) used it up, skipped its full check, and would have failed the size
  gate. The worker caught it before pushing. With several workers committing in parallel worktrees, an override
  granted for one piece of work can let a different, unreviewed commit skip every gate, and nothing says so.
- **#536:** the commit check is stopped after 600 s. A full check that passes on a large change takes longer:
  #650's 109-file change was refused twice on a quiet machine, then passed every gate run on its own (727 s of tests
  alone). So a passing check needs an override, and overrides granted for a passing check teach everyone to grant
  them. That's how #535's override came to exist.

## What Changes

- **An override belongs to the worktree and branch it was granted in.** The grant records both. The pending override
  is kept in that worktree's own git directory, so another worktree never finds it. The main checkout's path is the
  same as today.
- **A mismatch is refused and named, never skipped.** If a pending override's branch or worktree doesn't match where
  the refused action is, the action is refused as usual, the message adds where the override was granted, and the
  override stays pending. A pending override with no worktree or branch recorded (granted before this change) is
  never used: the message says to grant it again.
- **The grant message says where it applies:** the rule, the worktree's path and the branch.
- **The log stays in one place**, the shared `.git/troupe-guard/overrides.jsonl`, so removing a worktree loses no
  history. Each line gains the worktree and branch.
- **An edit into the repository's git directory is refused from any worktree.** Today the Claude hook refuses an edit
  under `.git/` inside the working tree, but a linked worktree's git directory (and the shared one) lies outside it,
  so an Edit or Write there isn't refused. Moving pending overrides into per-worktree git directories makes that
  route matter more, so it's closed here.
- **The commit check's limit fits real full-check durations:** the one constant, `CHECK_TIMEOUT_SECONDS`, goes from
  600 s to 1800 s (owner decision, 2026-12-08, design D5). It stays the same for every repository, and nothing a
  branch commits can raise it. A check still running at the limit is stopped and the commit refused, as now, and the
  message also says what to do if the check passes but needs longer.
- **Docs:** `docs/development-workflow.md`'s "Overrides" and "What a commit runs" say the new behaviour and the new
  limit.

## Capabilities

### New Capabilities

- `guard-overrides`: how a person lets one refused action through: "Overrides are granted by a person and recorded",
  moved from `development-workflow` and given the worktree and branch scope, plus the three new override
  requirements. Owner decision, 2026-12-08: the override rules get their own spec so `development-workflow` stays
  under its size ceiling, a step toward splitting it (#353).

### Modified Capabilities

- `development-workflow`: "Checks pass before a commit" gets the new limit; "Overrides are granted by a person and
  recorded" moves to `guard-overrides`.

## Impact

- **Code:** `scripts/guard.py` (grant, consume, the edit rule, `CHECK_TIMEOUT_SECONDS` and its refusal),
  `scripts/tests/test_guard_overrides.py`, `scripts/tests/test_guard_commit_rules.py`,
  `scripts/tests/test_guard_claude.py`, `scripts/tests/test_guard_docs.py`, `docs/development-workflow.md`.
- **Delivered file:** `scripts/guard.py` reaches troupe, website and claude-plugins. The plan shows one in-place change
  of it per target and no other delivered file. Each target's overrides then follow the new rules the moment the
  delivery lands.
- **People:** the owner grants an override from the worktree it's for (as today, `cd` there first). A pending override
  granted before delivery isn't used; it's granted again.
- **Agents:** no change to what they can do. A commit's check can run up to the new limit, so a commit that runs one
  stays in the background (already documented).
