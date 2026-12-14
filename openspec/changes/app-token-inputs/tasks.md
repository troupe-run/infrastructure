# Tasks

## 1. Decision

- [ ] 1.1 Owner chooses how the undeclared permissions are passed: step env (design D2, recommended) or `with:`
  inputs that keep the warning (alternative B). Record the answer here as "Done (owner)" with what was said.

## 2. The test that holds every token step to the pinned action

- [ ] 2.1 Add `scripts/tests/test_app_token_inputs.py` (design D3), with the declared inputs copied from the pinned
  `action.yml`. Verify it fails on main's workflows, naming the seven `app-id` steps and the two undeclared
  permissions, and that mutating a pin, adding `app-id` or adding an undeclared `with:` key each fails it with a
  message naming the input.

## 3. The workflows

- [ ] 3.1 tofu.yml and tofu-pr-plan.yml: `client-id: Iv23li53vCSupVT4fpP6` for `app-id: 5272634` in all seven steps;
  the drift job's `permission-issue-types` becomes `INPUT_PERMISSION-ISSUE-TYPES` in the step's `env:`, and its
  comment says why. Update `test_oob_job.py` and `test_milestone_review_workflow.py` to read permissions from `with:`
  and the `INPUT_PERMISSION-*` env, and the client ID. Verify both pass, and that dropping the env permission fails
  `test_oob_job.py` naming it.
- [ ] 3.2 auto-merge.yml: `permission-actions-variables` becomes `INPUT_PERMISSION-ACTIONS-VARIABLES` in the step's
  `env:`, and the comment says why. Update `test_auto_merge_workflow.py` the same way. Verify it passes, and that
  removing the env permission fails it naming the declared permission (spec: auto-merge, "The Variables input is
  dropped").
- [ ] 3.3 Verify `test_app_token_inputs.py` now passes, and `git grep -n "app-id:" .github` finds nothing.

## 4. Evidence

- [ ] 4.1 Record the probe (`troupe-run/infra-probe-app-token-inputs`, run 49222756556) in `evidence/probe.md`:
  each job's annotations, and the node action's output. Then delete the probe repository and verify
  `gh repo view troupe-run/infra-probe-app-token-inputs` fails.
- [ ] 4.2 `uv run scripts/check.py` passes in full (slot through the coordinator), and the pull request's plan shows
  no changes.

## Workflow follow-up

- After the merge, read the annotations of the next `tofu.yml` run on main (drift job and plan), the next
  `auto-merge.yml` run, and the next pull request's `tofu-pr-plan.yml` run. Record on #556 that none has an
  "Unexpected input" or "deprecated" annotation and that the drift job's issue-types check passed.
