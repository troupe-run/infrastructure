# Tasks

## 1. Tests first, against the unchanged guard (design D8)

- [ ] 1.1 For each item in design.md's "What must stay the same", name the test that covers it (in this task's
      evidence), and add one for item 6: a used override's log line holds `rule`, `reason`, `granted_by`,
      `granted_at`, `used_at` and `allowed` with their meanings. Verify they all pass on the unchanged
      `scripts/guard.py`
- [ ] 1.2 Add the new-behaviour tests: a commit in a second worktree is refused while the first has a pending
      `commit-checks` override, which stays pending and is then used there; a branch switched since the grant is
      refused, named and not used up; an override with no worktree or branch is never used and says to grant again; an
      unreadable one is refused, not a crash; an override is used during a rebase of its branch; a grant on a detached
      HEAD is refused; the grant message names the rule, worktree and branch; the log line adds `worktree` and
      `branch`; an Edit from a linked worktree into the main checkout's `.git/` is refused under `guard-tamper`.
      Verify each fails on the unchanged guard for the reason its name gives

## 2. Overrides belong to their worktree and branch (design D1-D4)

- [ ] 2.1 In `scripts/guard.py`, keep the pending override in the worktree's own git directory, record `worktree` and
      `branch` at the grant (refusing a detached HEAD), and say both in the grant message. Verify 1.2's grant tests
      pass, and 1.1's still do
- [ ] 2.2 Use an override only when its rule, worktree and branch all match; otherwise refuse as usual with a line
      saying where it was granted, or that it must be granted again (no scope, or unreadable), leaving it pending.
      Append each use to the shared log with `worktree` and `branch`. Verify every 1.1 and 1.2 test passes
- [ ] 2.3 Refuse an edit into the repository's git common directory from any worktree (design D7). Verify the 1.2
      edit test and the existing `.git/` edit tests pass
- [ ] 2.4 In `docs/development-workflow.md`, "Overrides": an override applies to one action in the worktree and on the
      branch it's granted in, so grant it from there; the grant says where; a mismatch is refused and named; one
      granted before this change is granted again; the log is shared and records both. Verify the docs tests and the
      size gate pass in the check

## 3. The commit check's limit (design D5, D6)

- [ ] 3.1 Set `CHECK_TIMEOUT_SECONDS` to 1800.0 and make the timeout refusal's fix say what to do when the check passes
      but needs longer. Extend the timeout test to check the fix's text. Verify `test_guard_commit_rules.py` passes
- [ ] 3.2 In `docs/development-workflow.md`, "What a commit runs": the commit is refused after 30 minutes, why, and
      that Claude Code's 600-second foreground limit is now shorter than the guard's, so a commit that runs a check
      runs in the background. Verify `test_the_docs_state_the_check_timeout` passes

## 4. Verify

- [ ] 4.1 Run `openspec validate override-worktree-check-limit-535 --strict` and verify it passes
- [ ] 4.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes
- [ ] 4.3 Rebase onto the latest `main` (with `--signoff`), and run the delivery preview for each target
      (`uv run scripts/delivery_preview.py run --target <name>` for troupe, website and claude-plugins). Verify each
      passes, and that the delivered files that differ from `main` are exactly `scripts/guard.py`
- [ ] 4.4 The plan, run by the owner in this worktree (`uv run scripts/tofu.py plan`, which needs their Touch ID), once
      the orchestrator says it's this change's turn. Verify it shows `scripts/guard.py` changing in troupe, website and
      claude-plugins, one in-place change per target, and nothing else

## Workflow follow-up

- Open the draft pull request with `Closes #535` and `Closes #536`.
- Archive, and put all evidence in the branch, before the owner approves the plan: push nothing after that.
- The owner merges by rebase, through the merge queue, and approves the apply.
- Check #535 and #536 are closed and their cards say Done; comment on each with the pull request and the archived
  change.
