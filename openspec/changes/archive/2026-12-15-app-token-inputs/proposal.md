# Proposal

## Why

Every run of the drift job warns twice when it mints its App token (#556): `Unexpected input(s)
'permission-issue-types'`, and `Input 'app-id' has been deprecated with message: Use 'client-id' instead.` The
evaluator's token in auto-merge.yml gets the same "Unexpected input" warning for `permission-actions-variables`
(#429). A warning on every run teaches readers to ignore warnings, and `app-id` is going away.

The pinned action, `actions/create-github-app-token` v3.4.0 (`f418cff3`, also the latest release), declares neither
permission as an input. It still grants both, because it builds the token from every `INPUT_PERMISSION-*`
environment variable (`lib/get-permissions-from-inputs.js`), not from its declared list. That's why the issue-types
and Variables reads work today. No supported input exists for either permission.

## What Changes

- Every token step that names the troupe-run-infrastructure App by `app-id: 5272634` (six in tofu.yml, one in
  tofu-pr-plan.yml) names it by its client ID, `Iv23li53vCSupVT4fpP6`, instead.
- The two permissions the action doesn't declare, issue types (drift job) and Variables (auto-merge's evaluator),
  are passed as the step's `INPUT_PERMISSION-*` environment variables instead of `with:` inputs. The runner warns
  only about `with:` keys, and the action reads the same variable either way, so the token is unchanged.
- A new test holds every create-github-app-token step in every workflow to the pinned action's declared inputs:
  no `app-id`, no undeclared `with:` key. The declared list is kept in the test with the SHA it was read from, and
  the test fails when a workflow pins another SHA, so a bump makes someone read the new action.yml.
- The existing tests that pin the token steps' inputs (drift job, milestone review, auto-merge) follow.

## Capabilities

### New Capabilities

- `app-tokens`: every App token step in this repository's workflows uses only the pinned action's declared inputs,
  and passes a permission the action doesn't declare as its environment variable. Its own capability rather than an
  addition to `ci-apply`, which would pass the size gate's limit, and whose apply job is only one of the workflows it
  covers (coordinator, 2026-12-15, following the owner's direction to split files rather than raise ceilings).

### Modified Capabilities

- `auto-merge`: the requirement that the evaluator's token asks for every declared permission now says the
  undeclared Variables permission is passed as the step's environment variable, not a `with:` input.

## Impact

- `.github/workflows/tofu.yml`, `.github/workflows/tofu-pr-plan.yml`, `.github/workflows/auto-merge.yml`. These are
  protected paths: the merge App won't queue the pull request, and the owner queues it.
- `scripts/tests/test_oob_job.py`, `scripts/tests/test_milestone_review_workflow.py`,
  `scripts/tests/test_auto_merge_workflow.py`, and a new `scripts/tests/test_app_token_inputs.py`.
- No delivered file changes: troupe, website and claude-plugins (`guard_targets`) already use `client-id` and only
  declared inputs (checked 2026-12-14 on each repository's default branch). No OpenTofu resource changes, so the plan
  shows no changes.
- tofu-pr-plan.yml runs as it is on main (`pull_request_target`), and the drift and auto-merge jobs run only on main,
  so this pull request's own runs can't show the warnings gone. A probe on a throwaway repository shows the runner's
  annotations before the merge, and the first runs on main after it are checked.
