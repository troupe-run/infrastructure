# Design

## Context

See proposal.md, "Why". `tofu.yml` today has, for pull requests, `changes` (no secrets: draft, Dependabot and paths
answer `plan`) and `pr-plan` (`plan (pull request)`, in `plan-pr`, with the pull request's own copy of the file). On a
merge queue's commit `pr-plan`'s condition is false, so it reports as skipped: that's how the required check passes in
the queue (merge-queue design D5). `tofu-pr-plan.yml` runs only on `pull_request_target`, and must stay that way: the
Actions event policy is an allowlist for that one event (plan-pr-members design D6).

## Goals / Non-Goals

**Goals:** one `plan (pull request)` run per pull request push, from `main`'s workflow; `plan-pr` closed to branches;
no test coverage lost when the old jobs go.

**Non-Goals:** changing how `tofu-pr-plan.yml` routes or plans; the merge queue's handling beyond keeping its skipped
report; `scripts/plan_needed.py`, which `plan_route.py` still uses.

## Decisions

### D1. `pr-plan` stays as a job that never runs

The merge queue needs a `plan (pull request)` check on its commit, and `tofu-pr-plan.yml` can't take `merge_group`
(the policy allows one event, and it would run with `main`'s ref anyway). So `tofu.yml` keeps a job named
`plan (pull request)` whose condition is never true: `if: ${{ false }}`, with no environment, no secrets, no
permissions beyond the workflow's `contents: read`, and one step that only echoes. GitHub reports a job skipped by its
`if` as a skipped check, which counts as passed, on every event `tofu.yml` runs on (the queue, CI on `main`, manual
and daily runs), as the job does today on all of those.

Alternative: keep `if: github.event_name == 'merge_group' && false`-style wording, or the old `pull_request`
condition. Both read as if the job could run. A literal false says what it is, and the comment says why it exists.

Alternative: drop it and stop requiring `plan (pull request)` in the queue. The ruleset requires it for pull requests
and the queue alike; splitting that changes `tofu/required-checks.json` and the rulesets, for no gain.

### D2. Tests follow the behaviour to where it lives now

- `test_tofu_drafts.py` and `test_tofu_dependabot.py` test `changes` alone. Drafts and Dependabot are decided in
  `plan_route.py` from the event (`test_plan_route.py`: `test_a_draft_isn_t_planned`,
  `test_a_dependabot_pull_request_isn_t_planned_whatever_it_changes`), and the `ready_for_review` type is pinned by
  `test_tofu_pr_plan_workflow.py`'s trigger check. Both files go; `test_tofu_merge_group.py` keeps the evaluator they
  imported.
- `test_tofu_merge_group.py` keeps "on a merge group no job runs and `pr-plan` reports as skipped", and adds that
  `pr-plan` runs on no event `tofu.yml` takes, holds no environment and reads no secret. The "evaluation can say yes"
  test, which needed `pr-plan`'s pull request condition, moves to another job whose condition can be true (`plan` on
  a green CI run on `main`), so the evaluator is still shown able to say yes. The `pr-7` concurrency case goes.
- `test_plan_display_workflow.py` and `test_milestone_review_workflow.py` key each shown plan by workflow and job:
  `tofu.yml`'s `plan` and `tofu-pr-plan.yml`'s `plan`. Their checks are unchanged.
- `test_plan_needed.py`'s `--no-project` check reads both workflows, so the pull request plan's `uv run`s keep the
  guarantee that lets `pyproject.toml` and `uv.lock` skip the plan (skip-plan-python-tooling design D3). Today that
  guarantee reached `tofu-pr-plan.yml` only through the step comparison with `pr-plan`.
- `test_tofu_pr_plan_workflow.py`'s step comparison with `pr-plan` goes: there's nothing left to compare with, and
  the display and milestone tests now pin those steps directly.
- `test_main_only_environments.py` gains `("repo_infrastructure", "plan-pr")`.
- `test_required_checks.py` read `plan (pull request)` from `tofu.yml`'s `pr-plan`, as a pull request job. It now
  reads `tofu-pr-plan.yml` too, counting `pull_request_target` as a pull request event, and leaves out its `route` as
  it does each `changes`. `NOT_REQUIRED`'s `plan` was claude-review.yml's own job, so it's named by file
  (`claude-review.yml:plan`) and no longer hides the pull request plan. A required check counts as reported on the
  merge queue when any job of that name runs in a workflow the queue triggers, skipped or not, which is how
  `tofu.yml`'s `pr-plan` reports for `tofu-pr-plan.yml`'s; a test shows that deleting `pr-plan` names
  `plan (pull request)` as blocking the queue.
- The display test also checks that `The plan holds no key` runs `plan_secrets.py` on both renderings, in both plan
  jobs. Before, only the step comparison tied the pull request plan's key check to `tofu.yml`'s.

### D3. Open pull requests rebase after the merge

A pull request's `pull_request` workflow is the copy on its merge commit. A pull request opened before this merges
still has the old `tofu.yml`, so a push to it runs the old `pr-plan`. Before the apply, that run waits for the owner
as now. After the apply, GitHub refuses it (`plan-pr` is main-only), which fails a `plan (pull request)` run and blocks
the pull request even though `tofu-pr-plan.yml`'s run passes (plan-pr-members design D7's probe). Rebasing onto
`main` removes the old trigger; the worker skill already rebases and has the owner close and reopen. The PR says so,
and the orchestrator hears it.

## Risks / Trade-offs

- [This pull request's own plan comes only from `tofu-pr-plan.yml`] → It changes `.github/` and a `.tf` file, so it
  takes the owner's route (`plan-pr`, approval). Its own `tofu.yml` has no `pull_request` trigger, so the branch's
  copy makes no plan run. If GitHub ran a second one anyway, it would show as a second `plan (pull request)`, which
  the PR body tells the owner to look for.
- [`if: ${{ false }}` might not report a check] → GitHub reports any job skipped by its condition, and every
  `merge_group` run today already reports `plan (pull request)` skipped from a condition that's false on that event;
  a literal false takes the same path. This pull request's own queue run is the first real check: if
  `plan (pull request)` didn't report there, the queue would hold it rather than land it, so nothing unsafe merges.
  It's checked after the merge (tasks).
- [The apply runs while a pre-change pull request is mid-review] → D3.

## Migration Plan

1. This pull request merges after the owner approves its `plan-pr` plan, which should show one in-place update of
   `github_repository_environment.ci["plan-pr"]` (adds `deployment_branch_policy` with custom branch policies) and one
   new `github_repository_environment_deployment_policy.main_only["plan-pr"]` (`branch_pattern = "main"`), and nothing
   else.
2. `plan (main)` shows the same two changes; the owner approves the apply.
3. After the apply: `gh api repos/troupe-run/infrastructure/environments/plan-pr` shows the custom branch policy, and
   its deployment policies list `main` only. The next ready pull request shows one `plan (pull request)`.
4. Open pull requests rebase (D3).

Rollback: revert the pull request. `plan-pr` opens to branches again on the next apply, and `tofu.yml` plans pull
requests again; nothing in between depends on either.
