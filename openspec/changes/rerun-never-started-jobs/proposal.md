# Proposal

## Why

A CI job that never got a runner turns a check red as if a test had failed. GitHub cancels the job after it can't
get a hosted runner: "The job was not acquired by Runner of type hosted even after multiple attempts". That takes
about 15 minutes, and has taken up to 112. Since 2026-11-18, 13 jobs across infrastructure, troupe and website never
started. All of them were macOS legs of CI, with none before 11-24 and 11 on 12-01 and 12-02. They caused 6
merge-queue drops, a red push to main and several red pull requests. Each one cost the owner a re-run or a re-queue,
after reading logs to learn that nothing had failed.

The owner decided (2026-12-02, #454) to fix this centrally, not with a macOS spot fix: one mechanism, delivered from
here to every repository, for every workflow and OS. macOS is only where it shows first. The evidence and both
probes are in design.md.

## What Changes

- **One definition of "never started".** A job is never-started only when all four hold: it's `cancelled`, its
  `runner_id` is 0 or absent, it has no steps, and its check run carries GitHub's "not acquired by Runner"
  annotation. The annotation is required. About 240 other jobs in the same window had no runner and no steps: our
  own cancel-in-progress ("Canceling since a higher priority waiting request"), and runs cancelled before their
  matrix expanded. Without the annotation they'd be read as capacity.
- **A new delivered script, `scripts/runner_capacity.py`** (standard library only), holds that definition and what
  follows from it. infrastructure holds it as the source, and troupe and website get it with the guard's files.
- **A new delivered workflow, `.github/workflows/rerun-capacity.yml`.** It runs on `workflow_run: completed` for
  every workflow (`"*"`, probed), except itself. It re-runs the run's failed jobs (`rerun-failed-jobs`) only when
  all of these hold:
  - every job that didn't pass or skip never started;
  - the run's attempt is below 3, so there are 3 attempts in all and at most 2 automatic re-runs;
  - the run is still the newest run of its workflow for its branch and event, so it never re-runs a superseded
    run, or cancels a newer run on main;
  - the run isn't a `merge_group` run.

  Its job summary says what it did, or why it didn't re-run.
- **Merge queue.** A `merge_group` run is never re-run. By the time it completes, the required check has failed and
  GitHub has removed the pull request from the queue, and a re-run doesn't put it back (probed). When every failure
  in a `merge_group` run never started, the workflow comments on the pull request: "Dropped from the merge queue
  for runner capacity, not a test failure … Re-queue with `gh pr merge <n> -R <repo> --auto --rebase`" (owner,
  2026-12-02). Nothing enqueues it
  again. Re-queuing stays the owner's act.
- **Aggregate checks name capacity.** `guard tests` (ci.yml) and `claude review completed` (claude-review.yml) run
  `runner_capacity.py legs` when a job they judge didn't pass. It names each never-started job as "no runner
  (GitHub capacity), not a test failure", and says what happens next: re-run automatically (attempt k of 3), re-run
  by hand once the attempts are used up, or re-queue in the merge queue. The check still fails, because the job
  wasn't tested.
- docs/development-workflow.md says what a never-started job is, what is re-run and what isn't, and that a dropped
  queue entry still needs a re-queue.

## Capabilities

### New Capabilities

- `runner-capacity`: what counts as a job that never got a runner, when a run is re-run for it, what a merge-queue
  drop for it gets, and how checks report it. It covers every workflow in every governed repository.

### Modified Capabilities

- `guard-delivery`: the guard's delivered files gain the capacity script and workflow, so troupe and website get
  them (a requirement like "The quality-gate module is delivered with the guard's files").
- `pr-review`: `claude review completed` gains read-only scopes and a checkout of the capacity script from the pull
  request's base, so it can name a review session that never got a runner. Neither step can change its verdict
  (owner, 2026-12-02, #454, option A; design D8). This narrows review-completed-check's "no token, no checkout".

## Impact

- New: `scripts/runner_capacity.py`, `.github/workflows/rerun-capacity.yml`, and their tests with real job and
  annotation payloads copied from runs 46762302993, 46865431013 and a superseded run.
- Changed: `.github/workflows/ci.yml` (`guard tests`), `.github/workflows/claude-review.yml` (`claude review
  completed`), `scripts/guard_tests_needed.py` (its paths list, since the new files are delivered),
  `tofu/guard_delivery.tf` (the delivered list), `docs/development-workflow.md`.
- Applying it delivers to troupe and website, after the owner approves the plan.
- Permissions: the re-run job gets `actions: write` and `pull-requests: write` from `GITHUB_TOKEN`, in the
  default-branch copy that `workflow_run` runs. It checks out nothing from the run it judges. The aggregates gain
  `actions: read` and `checks: read`.
- Not here: troupe's own `check` aggregate (`scripts/check_result.py` in troupe) calling `runner_capacity.py legs`.
  That's a troupe follow-up, filed by the orchestrator. website's `test` is a single job, so it has no aggregate.
- Runs the script with the pinned `uv run --no-config --no-project --python 3.14`, as main does since #456.
