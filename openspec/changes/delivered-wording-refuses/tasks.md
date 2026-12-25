# Tasks

## 1. Measure

- [ ] 1.1 Measure the rule on each target's `main` (troupe, website, claude-plugins), as delivered-wording's task 3.3
  did, with each target's own test files and delivered list; record every flag and whether it's a real copy or a false
  positive, and a control run that does flag. Expected: none of either. Any false positive goes to the orchestrator
  before anything refuses. Verify: the result is in this task and in the pull request's body.

## 2. Refuse

- [ ] 2.1 Set `WORDING_REFUSES = True` in `scripts/guard_wording.py`, and update its docstring, the module docstring and
  `guard_facts.py`'s note on `DELIVERED_WORDING_RULE`, which say it warns. Turn the test asserting the default to
  assert True, make the warning tests set it False, and add tests that at the default the commit hook refuses a
  staged copy and the `guard` check fails under `delivered-wording` (design D2). Verify: `uv run pytest
  scripts/tests/test_guard_wording.py scripts/tests/test_guard_wording_hooks.py` passes, and each new test fails with
  the switch set back to False.
- [ ] 2.2 Remove `next_step`'s "Unchanged wording: troupe's tests pin it" comment in `scripts/runner_capacity.py`,
  keeping the pointer to pace-capacity-retries design D5 if it still explains the wording. Verify: `grep -n
  "tests pin it" scripts/` finds nothing.
- [ ] 2.3 Make the rule's row in docs/development-workflow.md say the commit hook and the `guard` check refuse, and its
  fix name what the refusal names. Verify: `grep -rn "warn" docs/development-workflow.md` shows nothing saying the
  rule warns, and `uv run scripts/check.py` passes (full check, with the slot).

## 3. Before the delivery

- [ ] 3.1 Measure again on each target's `main` (design, Risks), and put the result in the pull request. Verify: no
  flags on any target.

## Workflow follow-up

- After the merge and the owner's approval of the plan, each target's `delivery preview` passes, which shows no
  target test copies delivered wording; send the run links to the orchestrator.
- The pull request closes #672, which, as the last of #658's sub-issues, closes #658; check both cards say Done.
