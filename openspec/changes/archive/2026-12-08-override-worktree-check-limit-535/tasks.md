# Tasks

## 1. Tests first, against the unchanged guard (design D8)

- [x] 1.1 For each item in design.md's "What must stay the same", name the test that covers it (in this task's
      evidence), and add one for item 6: a used override's log line holds `rule`, `reason`, `granted_by`,
      `granted_at`, `used_at` and `allowed` with their meanings. Verify they all pass on the unchanged
      `scripts/guard.py` (they did: 19 passed in `test_guard_overrides.py` on 35586eea's guard, the new
      `test_a_used_override_s_log_line_keeps_its_fields_and_their_meanings` among them). The items' tests: 1
      `test_granting_an_override_records_the_rule_reason_and_who`,
      `test_a_git_hook_override_allows_one_commit_then_the_rule_applies_again`; 2
      `test_an_override_for_one_rule_doesn_t_unlock_another`,
      `test_an_allow_list_override_doesn_t_unlock_an_owner_only_refusal`; 3 `test_an_unknown_rule_can_t_be_overridden`,
      `test_tampering_can_never_be_overridden`, `test_the_ci_only_openspec_rule_can_t_be_overridden`,
      `test_an_override_needs_a_reason`, `test_an_override_needs_an_identity`; 4
      `test_agent_commands_that_grant_or_touch_overrides_are_refused`,
      `test_editing_under_dot_git_is_refused_as_tampering`,
      `test_a_tamper_refusal_isn_t_unlocked_by_a_pending_override`; 5
      `test_a_local_override_doesn_t_excuse_anything_on_github`; 6 the new test; 7
      `test_a_claude_rule_override_allows_one_edit_and_is_logged`,
      `test_an_owner_only_override_lets_exactly_one_command_through`,
      `test_a_refusal_excused_by_an_override_gets_no_grant`; 8 `test_the_check_is_announced_and_its_output_streamed`,
      `test_a_check_that_runs_past_the_timeout_is_stopped_and_refused`,
      `test_the_check_timeout_default_is_defined_once` and the scope tests in `test_guard_commit_rules.py`
- [x] 1.2 Add the new-behaviour tests: a commit in a second worktree is refused while the first has a pending
      `commit-checks` override, which stays pending and is then used there; a branch switched since the grant is
      refused, named and not used up; an override with no worktree or branch is never used and says to grant again; an
      unreadable one is refused, not a crash; an override is used during a rebase of its branch; a grant on a detached
      HEAD is refused; the grant message names the rule, worktree and branch; the log line adds `worktree` and
      `branch`; an Edit from a linked worktree into the main checkout's `.git/` is refused under `guard-tamper`.
      Verify each fails on the unchanged guard for the reason its name gives (13 failed, each so: the second
      worktree's commit with a failing check went through on the first's override, reproducing #535; the pending
      override was in the shared directory; the grant message named no branch; the log had no `worktree`; the other
      branch's, other path's and unscoped overrides were used; unreadable ones raised `JSONDecodeError` or
      `AttributeError`; a detached grant didn't raise; the edits were allowed. The rebase test failed only on the
      log's missing `branch`: using the override during a rebase already worked, and still does)

## 2. Overrides belong to their worktree and branch (design D1-D4)

- [x] 2.1 In `scripts/guard.py`, keep the pending override in the worktree's own git directory, record `worktree` and
      `branch` at the grant (refusing a detached HEAD), and say both in the grant message. Verify 1.2's grant tests
      pass, and 1.1's still do (they did)
- [x] 2.2 Use an override only when its rule, worktree and branch all match; otherwise refuse as usual with a line
      saying where it was granted, or that it must be granted again (no scope, or unreadable), leaving it pending.
      Append each use to the shared log with `worktree` and `branch`. Verify every 1.1 and 1.2 test passes (669 passed across
      `test_guard_overrides.py`, `test_guard_claude.py`, `test_guard_gh.py` and `test_guard_push_and_ci.py`)
- [x] 2.3 Refuse an edit into the repository's git common directory from any worktree (design D7). Verify the 1.2
      edit test and the existing `.git/` edit tests pass (they did, in the same run); the docs' `guard-tamper` row
      says it's from any worktree
- [x] 2.4 In `docs/development-workflow.md`, "Overrides": an override applies to one action in the worktree and on the
      branch it's granted in, so grant it from there; the grant says where; a mismatch is refused and named; one
      granted before this change is granted again; the log is shared and records both. Verify the docs tests and the
      size gate pass in the check (in 4.2's run)

- [x] 2.5 Act on the review of the change (design D7's case and bare-repository rules, D9, D10): an edit naming the
      git directory in another case is refused; a bare repository's worktree inside its git directory is edited as a
      working tree; an edit decision outside a git repository doesn't crash; a git hook judges the worktree it runs
      in whatever `CLAUDE_PROJECT_DIR` names; a partly scoped override is never used; an override another hook used
      first isn't used twice. Verify each new test fails on the unchanged guard except the regression guard (7 failed,
      each for the reason its name gives, the bare repository's only on its git-file edit; the outside-a-repository
      test passed there, as it should), and that the guard's suites pass (850 passed across the
      override, Claude, gh, push-and-CI, commit-rules, git-hook and session tests)

- [x] 2.6 Act on the second review (design D9's grant entry, D11): an edit whose path names the override directory, in
      any case, is refused before the repository is looked up, so from inside a `.git` directory or into another
      repository too; a grant is for the worktree the person is in, whatever `CLAUDE_PROJECT_DIR` names. Verify the
      new tests fail on the unchanged guard except the ordinary-edit guard (4 failed for the reason their names
      give; the ordinary edit passed there, as it should), and that the guard's suites pass (958 passed with the
      force-push tests added) and `mypy --strict` is clean. After review on GitHub, an edit into a sibling worktree
      inside a bare repository is allowed as outside this one, its git files still refused; its test fails on the guard
      before (228 passed in the override and Claude tests after)

## 3. The commit check's limit (design D5, D6)

- [x] 3.1 Set `CHECK_TIMEOUT_SECONDS` to 1800.0 and make the timeout refusal's fix say what to do when the check passes
      but needs longer. Extend the timeout test to check the fix's text. Verify `test_guard_commit_rules.py` passes (it
      did: 172 passed with the docs and override tests). After review, a test that the limit is over
      twice the longest passing check seen (727 s of tests on troupe #650's change); it fails on `main`'s 600 s
- [x] 3.2 In `docs/development-workflow.md`, "What a commit runs": the commit is refused after 30 minutes, why, and
      that Claude Code's 600-second foreground limit is now shorter than the guard's, so a commit that runs a check
      runs in the background. Verify `test_the_docs_state_the_check_timeout` passes (it did, in the same run)

## 4. Verify

- [x] 4.1 Run `openspec validate override-worktree-check-limit-535 --strict` and verify it passes (valid)
- [x] 4.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (the
      first run failed the size gate on `docs/development-workflow.md`, so the docs were cut to fit its ceiling, 99,327
      bytes; then one Hypothesis deadline failure under load in an untouched test, raised as #545; then all gates
      passed at the commits: 4910 passed, 25 skipped on 4584f504, and 4915 passed, 25 skipped on d01c31ee)
- [x] 4.3 Rebase onto the latest `main` (with `--signoff`), and run the delivery preview for each target
      (`uv run scripts/delivery_preview.py run --target <name>` for troupe, website and claude-plugins). Verify each
      passes, and that the delivered files that differ from `main` are exactly `scripts/guard.py` (`main` hadn't moved
      from 861ccd5c, so no rebase was needed; `delivery_preview.py changed` named `scripts/guard.py` only, in each of
      claude-plugins, troupe and website, and nothing from `main` itself; each target's
      `uv run scripts/check.py --delivery` passed, troupe's with 1149 passed, 2 skipped; again on 1f6a5ed7, after review
      changed `scripts/guard.py`: the same one file per target, and all three passed, troupe's tests in 110 s)
- [x] 4.4 The plan, run by the owner in this worktree (`uv run scripts/tofu.py plan`, which needs their Touch ID), once
      the orchestrator says it's this change's turn. Verify it shows `scripts/guard.py` changing in troupe, website and
      claude-plugins, one in-place change per target, and nothing else (owner, 2026-12-08 20:05 AEST, on d01c31ee over
      main 861ccd5c: "Plan: 0 to add, 3 to change, 0 to destroy", the three in-place updates of
      `github_repository_file.guard` for `scripts/guard.py` in claude-plugins, troupe and website, each b58d3a88b07c to
      2541f4dfce19, which are the sha256 of `main`'s guard and this branch's, and nothing else. Review then changed
      `scripts/guard.py`, so the owner planned again: 2026-12-08 21:04 AEST, on 1f6a5ed7 over main 861ccd5c, "Plan: 0
      to add, 3 to change, 0 to destroy", the same three updates, each b58d3a88b07c to 91fc5fea591b, this branch's
      guard, and nothing else)

## 5. The override rules' own spec (design D12)

- [x] 5.1 Move "Overrides are granted by a person and recorded" from the `development-workflow` delta to a new
      `guard-overrides` spec, with the three new override requirements, after CI's size gate failed on the first
      archive (`development-workflow` at 107,126 bytes against 103,424). Verify `openspec validate --strict` passes,
      and that after the archive the full check, size gate included, passes on the synced specs (valid; after the archive,
      `openspec validate --specs --strict` passed 32 of 32, `development-workflow` was 102,477 bytes and
      `guard-overrides` 4,975, and `uv run scripts/check.py` passed every gate: 4915 passed, 25 skipped)

## Workflow follow-up

- Open the draft pull request with `Closes #535` and `Closes #536`.
- Archive, and put all evidence in the branch, before the owner approves the plan: push nothing after that.
- The owner merges by rebase, through the merge queue, and approves the apply.
- Check #535 and #536 are closed and their cards say Done; comment on each with the pull request and the archived
  change.
