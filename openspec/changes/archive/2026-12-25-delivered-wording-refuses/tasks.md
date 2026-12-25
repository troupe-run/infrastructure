# Tasks

## 1. Measure

- [x] 1.1 Measure the rule on each target's `main` (troupe, website, claude-plugins), as delivered-wording's task 3.3
  did, with each target's own test files and delivered list; record every flag and whether it's a real copy or a false
  positive, and a control run that does flag. Expected: none of either. Any false positive goes to the orchestrator
  before anything refuses. Verify: the result is in this task and in the pull request's body.

  Done 2026-12-25, with `/tmp/w672/tools/measure.py` (not kept: it runs `wording_copies` over each target's
  `git ls-files`, with the target's `.github/guard-delivery.json`), sent to the orchestrator:
  - troupe 90ac1a06 (49 delivered, 782 test files): 0 flags, 9.6 s at load ~47.
  - website 1a38b175 (40, 6): 0 flags. claude-plugins 661f4cb6 (40, 6): 0 flags.
  - Control: troupe abb58df2 (troupe#949's parent) gives 5 flags, all real pins that #949 removed.

## 2. Refuse

- [x] 2.1 Set `WORDING_REFUSES = True` in `scripts/guard_wording.py`, and update its docstring, the module docstring and
  `guard_facts.py`'s note on `DELIVERED_WORDING_RULE`, which say it warns. Turn the test asserting the default to
  assert True, make the warning tests set it False, and add tests that at the default the commit hook refuses a
  staged copy and the `guard` check fails under `delivered-wording` (design D2). Verify: `uv run pytest
  scripts/tests/test_guard_wording.py scripts/tests/test_guard_wording_hooks.py` passes, and each new test fails with
  the switch set back to False.

  Done: 28 passed. With the switch set False, `test_the_rule_refuses_by_default`, the hook's
  `test_a_staged_copying_test_is_refused_under_delivered_wording` and the check's
  `test_the_check_fails_under_delivered_wording_on_a_copying_test` fail (and the hook's warning test, whose helper
  checks the copy says True).
- [x] 2.2 Remove `next_step`'s "Unchanged wording: troupe's tests pin it" comment in `scripts/runner_capacity.py`,
  keeping the pointer to pace-capacity-retries design D5 if it still explains the wording. Verify: `grep -n
  "tests pin it" scripts/` finds nothing.

  Done: the comment now says only that auto-merge's comment gives the pace (D5); the grep finds nothing.
- [x] 2.3 Make the rule's row in docs/development-workflow.md say the commit hook and the `guard` check refuse, and its
  fix name what the refusal names. Verify: `grep -rn "warn" docs/development-workflow.md` shows nothing saying the
  rule warns, and `uv run scripts/check.py` passes (full check, with the slot).

  Done: the row says the hook refuses and the check fails; the grep shows only the row naming the switch that would
  turn it back. `uv run scripts/check.py` passed on 2026-12-25 (tests 220 s; size notes only the doc's existing
  69,590 bytes).

## 3. Before the delivery

- [x] 3.1 Measure again on each target's `main` (design, Risks), and put the result in the pull request. Verify: no
  flags on any target.

  Done 2026-12-25, after Claude's clean review of c4c423f5: each target's `main` is where 1.1 measured it (troupe
  90ac1a06, website 1a38b175, claude-plugins 661f4cb6), and each gives 0 flags.

## Workflow follow-up

- After the merge and the owner's approval of the plan, each target's `delivery preview` passes, which shows no
  target test copies delivered wording; send the run links to the orchestrator.
- The pull request closes #672, which, as the last of #658's sub-issues, closes #658; check both cards say Done.
