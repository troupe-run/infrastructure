# Tasks

## 1. Probe

- [x] 1.1 In troupe-run/infra-probe-prt-env, check that a branch's workflow naming an environment that is main-only
  and has a required reviewer fails without asking for a review (the spec's "can't ask for the owner's approval").
  Verify: the run's job fails at once with GitHub's branch-protection message, and the run shows no pending review
  (`gh api repos/troupe-run/infra-probe-prt-env/actions/runs/<id>/pending_deployments` is empty). Undo the probe's
  environment change afterwards. Done (2026-12-06): environment `gated-main` (the owner as required reviewer, custom
  branch policy `main`); a push to branch `probe-gated-main` naming it failed at once, run 47636316097, "The deployment
  was rejected or didn't satisfy other protection rules", with `pending_deployments` and `approvals` both `[]`. The
  environment and branch were deleted afterwards.

## 2. tofu.yml stops planning pull requests

- [x] 2.1 Remove the `pull_request` trigger and the `changes` job; reduce `pr-plan` to the never-running report of
  design D1 (`if: ${{ false }}`, no environment, no secrets, one echo step); drop the pull request branch of the
  concurrency group and of `cancel-in-progress`; rewrite the header table and the `merge_group` comment so they
  describe only what stays. Verify: `actionlint`/`uv run scripts/check.py` passes on the workflow. Done:
  `uv run scripts/check.py`, all gates passed (4738 passed, 25 skipped).
- [x] 2.2 Update the tests (design D2): delete `test_tofu_drafts.py` and `test_tofu_dependabot.py`; in
  `test_tofu_merge_group.py` keep the merge-group test, add that `pr-plan` runs on no event and holds no environment
  or secret, move the "evaluation can say yes" test to `plan`, and drop the `pr-7` case; in
  `test_tofu_pr_plan_workflow.py` drop the step comparison; key `test_plan_display_workflow.py` and
  `test_milestone_review_workflow.py` by workflow and job (`tofu.yml`'s `plan`, `tofu-pr-plan.yml`'s `plan`); make
  `test_plan_needed.py`'s `--no-project` check read both workflows. Verify: each changed test fails when the property
  it names is broken (break it by hand once), and `uv run scripts/check.py` passes. Done: also
  `test_required_checks.py` (design D2), and the display test now checks the key check's command. Broken by hand:
  the milestone token's `permission-issues: write` in `tofu-pr-plan.yml` failed
  `test_the_token_is_the_infrastructure_app_s_reading_issues_and_pull_requests_only`; dropping `--no-project` from its
  key check failed `test_every_uv_run_in_the_plan_workflows_passes_no_project`; the merge-group, display and
  required-checks files carry their own breakage tests (`test_a_pr_plan_that_could_plan_is_named`, `no_key_check`,
  `test_the_pull_request_plan_blocks_the_queue_without_tofu_yml_s_report`). `uv run scripts/check.py`: all gates
  passed.

## 3. plan-pr is main-only

- [x] 3.1 Set `plan-pr` to `main_only = true` in `tofu/environments.tf` and rewrite its header table and note; add
  `("repo_infrastructure", "plan-pr")` to `test_main_only_environments.py`. Verify: the test fails with `plan-pr`
  set back to `main_only = false`, and passes as changed; `tofu fmt -check` and `tofu validate` pass. Done: with
  `main_only = false`, `test_the_declared_environments_are_main_only` failed; with `approval = false`, it named
  "plan-pr: the owner isn't a required reviewer". The admin-bypass and no-reviewer tests now list `plan-pr` too.
  `tofu fmt -check` and `tofu validate` passed.
- [x] 3.2 Update `README.md`: the environments table shows `plan-pr` as `main` only, and the paragraph on why a
  member's plan needs no approval says both pull request plan environments are main-only. Verify: a grep for
  `any branch`, `pr-plan`, `changes` job and `step 2` across `README.md`, `docs/`, `CLAUDE.md`, `.github/` and
  `tofu/` shows no text that says `tofu.yml` plans pull requests or `plan-pr` is open to branches. Done: the grep
  found three "As in pr-plan" comments in `tofu.yml`, now "As in tofu-pr-plan.yml"; its other hits describe
  `tofu-pr-plan.yml`'s routing job, the remaining `pr-plan` report job, or (README) the threat the design avoids.

## 4. Evidence

- [x] 4.1 `uv run scripts/check.py` passes on the branch head, with its output summarised in the PR. Done: the guard's
  commit hook ran it on adacc40: all gates passed, 4738 passed and 25 skipped (tflint skipped locally; CI runs it).

## Workflow follow-up

- The pull request's own plan comes from `tofu-pr-plan.yml` alone, on the owner's route (`plan-pr`, approval), since
  it changes `.github/` and a `.tf` file. It should show one in-place update of
  `github_repository_environment.ci["plan-pr"]` (a `deployment_branch_policy` with custom branch policies) and one
  new `github_repository_environment_deployment_policy.main_only["plan-pr"]` (`branch_pattern = "main"`), and
  nothing else; no delivered file changes, so troupe and website get nothing. There is no second
  `plan (pull request)` run: the branch's `tofu.yml` no longer takes `pull_request`. The plan of `main` after the merge
  shows the same two changes.
- After the apply: `gh api repos/troupe-run/infrastructure/environments/plan-pr --jq .deployment_branch_policy` shows
  custom branch policies, and its deployment policies list `main` only. The merge queue run reported
  `plan (pull request)` skipped. The next ready pull request shows one `plan (pull request)`.
- Open pull requests whose branches predate the merge rebase onto `main` (design D3).
- The owner deletes troupe-run/infra-probe-prt-env (plan-pr-members follow-up).
