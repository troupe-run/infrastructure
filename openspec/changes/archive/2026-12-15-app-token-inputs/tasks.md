# Tasks

## 1. Decision

- [x] 1.1 Owner chooses how the undeclared permissions are passed: step env (design D2, recommended) or `with:`
  inputs that keep the warning (alternative B). Record the answer here as "Done (owner)" with what was said.
  Done (owner, 2026-12-14, through the coordinator): "option A. Pass the two undeclared permissions as step env, with
  the test holding every token step to the pinned action.yml's inputs."

## 2. The test that holds every token step to the pinned action

- [x] 2.1 Add `scripts/tests/test_app_token_inputs.py` (design D3), with the declared inputs copied from the pinned
  `action.yml`. Verify it fails on main's workflows, naming the seven `app-id` steps and the two undeclared
  permissions, and that mutating a pin, adding `app-id` or adding an undeclared `with:` key each fails it with a
  message naming the input.
  Done: `DECLARED` equals the pinned `action.yml`'s `inputs` keys (compared in Python, 2026-12-14: no difference).
  On main's workflows `test_every_token_step_gives_only_declared_inputs` failed with 9 problems: seven
  `gives deprecated app-id: give client-id instead`, and `permission-issue-types` and
  `permission-actions-variables`, each naming its `INPUT_PERMISSION-*` variable. The four
  `test_each_wrong_input_is_named` cases (another pin, `app-id`, an undeclared permission, an undeclared input) each
  fail `problems` with exactly one message containing the input.

## 3. The workflows

- [x] 3.1 tofu.yml and tofu-pr-plan.yml: `client-id: Iv23li53vCSupVT4fpP6` for `app-id: 5272634` in all seven steps;
  the drift job's `permission-issue-types` becomes `INPUT_PERMISSION-ISSUE-TYPES` in the step's `env:`, and its
  comment says why. Update `test_oob_job.py` and `test_milestone_review_workflow.py` to read permissions from `with:`
  and the `INPUT_PERMISSION-*` env, and the client ID. Verify both pass, and that dropping the env permission fails
  `test_oob_job.py` naming it.
  Done: both modules pass. `test_oob_job.py`'s mutations popping `INPUT_PERMISSION-ISSUE-TYPES` ("oob's token asks
  for") and setting it to `write` ("permission-issue-types: 'write', not read") each fail `problems` as named.
- [x] 3.2 auto-merge.yml: `permission-actions-variables` becomes `INPUT_PERMISSION-ACTIONS-VARIABLES` in the step's
  `env:`, and the comment says why. Update `test_auto_merge_workflow.py` the same way. Verify it passes, and that
  removing the env permission fails it naming the declared permission (spec: auto-merge, "The Variables input is
  dropped").
  Done: passes; the mutation popping `INPUT_PERMISSION-ACTIONS-VARIABLES` fails it with "declared permissions".
  `oob/README.md`, "App tokens in workflows", now says to pass such a permission as the step's env.
- [x] 3.3 Verify `test_app_token_inputs.py` now passes, and `git grep -n "app-id:" .github` finds nothing.
  Done: 61 passed across `test_app_token_inputs.py`, `test_oob_job.py`, `test_milestone_review_workflow.py` and
  `test_auto_merge_workflow.py`; ruff and `mypy --strict` clean on them; `git grep -n "app-id:" .github` is empty.

## 4. Evidence

- [x] 4.1 Record the probe (`troupe-run/infra-probe-app-token-inputs`, run 49222756556) here: each job's
  annotations, and the node action's output. Then delete the probe repository and verify
  `gh repo view troupe-run/infra-probe-app-token-inputs` fails.
  Done (2026-12-14). Each job minted with the pinned action and the dummy key `not-a-key`:
  - `old-inputs` (`app-id: 5272634`, `with: permission-issues, permission-issue-types`): warning "Unexpected
    input(s) 'permission-issue-types', valid inputs are [...]", warning "Input 'app-id' has been deprecated with
    message: Use 'client-id' instead.", failure "Invalid keyData".
  - `new-inputs` (`client-id: Iv23li53vCSupVT4fpP6`, `with: permission-issues`,
    `env: INPUT_PERMISSION-ISSUE-TYPES: read`): failure "Invalid keyData" only.
  - `env-reaches-node-action` (a local node24 action declaring `permission-issues`, given it under `with:` and
    `INPUT_PERMISSION-ISSUE-TYPES`, `INPUT_PERMISSION-ACTIONS-VARIABLES` under `env:`): no annotation. It printed
    `{"INPUT_PERMISSION-ISSUE-TYPES":"read","INPUT_PERMISSION-ACTIONS-VARIABLES":"read","INPUT_PERMISSION-ISSUES":"read"}`.
  `gh repo delete troupe-run/infra-probe-app-token-inputs --yes`; then `gh repo view` answered "Could not resolve
  to a Repository".
- [x] 4.2 `uv run scripts/check.py` passes in full (slot through the coordinator), and the pull request's plan shows
  no changes.
  Done (2026-12-14). The full check passed on the build commit 86ba5320, with the slot, in 180s. The pull request's
  CI plan waits for the owner's approval, since the change touches workflows. So the owner ran the plan locally in
  this worktree on branch `app-token-inputs` (2026-12-14 20:41 AEST). `uv run scripts/tofu.py plan` refreshed every
  resource and ended "No changes. Your infrastructure matches the configuration." The change is workflow-only.

## Workflow follow-up

- After the merge, read the annotations of the next `tofu.yml` run on main (drift job and plan), the next
  `auto-merge.yml` run, and the next pull request's `tofu-pr-plan.yml` run. Record on #556 that none has an
  "Unexpected input" or "deprecated" annotation and that the drift job's issue-types check passed.
