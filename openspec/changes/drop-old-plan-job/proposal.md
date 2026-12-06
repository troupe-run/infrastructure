# Proposal

## Why

Step 1 of plan-pr-members (#507, design D7) added `tofu-pr-plan.yml`, which plans each pull request from `main`'s copy
of itself through `pull_request_target`. It left `tofu.yml`'s old `pr-plan` in place, because step 1's own pull
request needed a `plan (pull request)` from `main`. That's done: #505 has merged, the owner set `plan-pr-member`'s
secrets and made the Actions event policy ("pull request plan", id 24662), and the drift check is clean apart from
#510's Purpose line.

So every pull request now gets two `plan (pull request)` runs, and the old one still waits for the owner, member or
not. It also keeps `plan-pr` open to any branch, since the old job runs the pull request's own copy of `tofu.yml`. This
is step 2 (#506): remove the old job, and close `plan-pr` to branches.

## What Changes

- `tofu.yml` stops planning pull requests: its `pull_request` trigger and its `changes` job go. `pr-plan` stays only as
  the merge queue's skipped report of `plan (pull request)`: no environment, no secret, no steps that do anything. The
  concurrency group loses its pull request branch.
- `plan-pr` becomes main-only (`main_only = true` in `tofu/environments.tf`). No pull request plan runs from a branch
  any more, so no branch's own workflow can name it, or even ask for the owner's approval through it.
- Tests that pinned the old jobs move or go:
  - the draft and Dependabot tests of `changes` go: `plan_route.py` decides both now, and `test_plan_route.py` covers
    them;
  - the tests that pinned `pr-plan`'s steps (the plan display, the milestone list, the step comparison) pin
    `tofu-pr-plan.yml`'s `plan` job instead;
  - the `--no-project` check of every `uv run` covers `tofu-pr-plan.yml` too, since `pr-plan` no longer carries it;
  - `test_main_only_environments.py` adds `plan-pr`.
- The docs say what stays true: `tofu.yml`'s and `environments.tf`'s headers lose their "until step 2" notes, and the
  README's environments table shows `plan-pr` as main-only.
- The `ci-apply` spec tightens: a pull request's run gets a credential only from `main`'s copy of the pull request plan
  workflow, in an environment only `main` may deploy to. That holds for both pull request plan environments (the
  #506 comment from #508's review).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ci-apply`: "A pull request's run gets a credential only through main's workflow or the owner's approval" becomes
  "only through main's workflow": every pull request run with a credential comes from `main`'s pull request plan
  workflow, in a main-only environment, with the owner's approval on the `plan-pr` route. "A branch's own workflow
  can't take the approval-free credential" widens to both pull request plan environments.

## Impact

- `.github/workflows/tofu.yml`: the `pull_request` trigger, `changes`, and `pr-plan`'s plan steps go; its header and
  concurrency change.
- `tofu/environments.tf`: `plan-pr` gets a deployment branch policy for `main`. The plan shows an in-place update of
  `github_repository_environment.ci["plan-pr"]` and one new `github_repository_environment_deployment_policy`.
- `scripts/tests/`: `test_tofu_drafts.py` and `test_tofu_dependabot.py` go; `test_tofu_merge_group.py`,
  `test_plan_needed.py`, `test_tofu_pr_plan_workflow.py`, `test_plan_display_workflow.py`,
  `test_milestone_review_workflow.py`, `test_main_only_environments.py` and `test_required_checks.py` change.
- `README.md`: the environments table and the paragraph on why a member's plan needs no approval.
- `scripts/plan_needed.py` stays: `plan_route.py` uses it.
- No delivered file changes, so neither guard target (troupe, website) is touched.
- An open pull request whose branch predates this change still carries the old `tofu.yml`, so its next push runs the
  old `pr-plan`, which GitHub refuses once `plan-pr` is main-only. Rebasing it onto `main` clears that (design D3).
- Closes #506, and #505.
