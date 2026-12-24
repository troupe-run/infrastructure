# Proposal

## Why

A job GitHub can't get a runner for is already re-run, and a merge-queue drop for it re-queued, but both are counts
with no pacing, and a capacity outage outlasts them (#655). On 2026-12-23, macOS arm64 capacity held troupe#908 and
infrastructure#652 for over 12 hours with every other leg green. troupe run 51329846292 used its three attempts from
12:15 to 13:14 (two of them automatic). After that the owner re-ran it by hand, roughly hourly, until a runner took
the leg at about 00:33 the next day (run 51447643065, attempt 4). The owner's interim rule (2026-12-24) is exactly
that hand re-run, once an hour. This change makes it automatic, for every governed repository, every workflow and
every OS.

## What Changes

- **A capacity miss never stands in for a pass** (owner, 2026-12-24). The aggregates (`guard tests`, troupe's
  `check`, `claude review completed`, `delivery preview`) keep failing on a leg that never got a runner. A pull
  request merges only once a runner has tested every leg, including in its merge group.
- **The immediate re-runs stay**: `rerun-capacity.yml`'s completion judge still re-runs a capacity-only run at once,
  up to attempt 3.
- **Then hourly, until 24 hours after attempt 1.** `rerun-capacity.yml` gets an hourly schedule. Its sweep lists each
  run that has finished without passing in the last 24 hours, judges it with `runner_capacity.py`'s one rule, and
  re-runs the failed jobs when:
  - the run's only failures never got a runner;
  - its last attempt finished at least 30 minutes ago;
  - it's still the newest run of its workflow on its branch;
  - for a pull request's run, the pull request is open and its head is the run's head.

  Past 24 hours, the summary and the aggregates give the hand re-run, `gh run rerun <id> -R <repo> --failed`.
- **The sweep re-runs Dependabot's runs too** (owner, 2026-12-24). The completion judge can't: GitHub gives it a
  read-only token for them. The sweep's scheduled token can, and the sweep reads only the API and runs no pull
  request code. Its re-run is by `github-actions[bot]`, which auto-merge already treats as not a push (`rerunners`).
- **The merge queue's own run must still get its runner** (owner, 2026-12-24). auto-merge keeps its 4 immediate
  re-queues of a head dropped for no runner. After that it re-queues the head once an hour, until 24 hours after the
  head's first re-queue. Then the record's cap row hands the head to the owner with the command, as today. A drop
  that isn't due yet is waited on with no row written, so a later run still judges it. The flaky-leg cap of 2 is
  unchanged.
- **What the aggregates say next** changes to match: past attempt 3, "re-run hourly while it's the newest run,
  until <time>, then by hand". A merge group's wording is unchanged (design D5).
- No fallback to another runner type (owner, 2026-12-24: no Intel fallback, and no follow-up issue).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runner-capacity`: the re-run bound becomes 3 immediate attempts, then hourly until 24 hours after attempt 1. A
  scheduled sweep does the hourly re-runs, including Dependabot's runs. An aggregate's "what happens next" names the
  hourly re-runs and when they end. It's stated that a never-started job never passes a check.
- `auto-merge`: the no-runner re-queue cap becomes 4 immediate re-queues, then hourly until 24 hours after the
  head's first re-queue, waiting without a record row between them.

## Impact

- `.github/workflows/rerun-capacity.yml` (delivered): an hourly `schedule` and a `sweep` job.
- `scripts/runner_capacity.py` (delivered): the pacing constants, and the aggregate's next step.
- `scripts/runner_capacity_sweep.py` (new, delivered): the sweep, split out so `runner_capacity.py` stays one
  review's read.
- `tofu/guard_delivery.tf`: the new script joins the guard's files. A delivery then writes
  `rerun-capacity.yml`, `runner_capacity.py` and `runner_capacity_sweep.py` to every target in `guard_targets`:
  troupe, website and claude-plugins.
- `scripts/guard_tests_needed.py`: the new script is one of the paths that run the guard's legs.
- `scripts/auto_merge_requeue.py`: the paced no-runner re-queue.
- `scripts/watched-schedules.json`: `rerun-capacity.yml` in infrastructure and in each target, so a schedule GitHub
  turns off is reported.
- Tests: `scripts/tests/test_runner_capacity.py`, a new `scripts/tests/test_runner_capacity_sweep.py`,
  `scripts/tests/test_rerun_capacity_workflow.py` and `scripts/tests/test_auto_merge_requeue.py`, with troupe run
  51329846292's attempts replayed.
- Docs: `docs/development-workflow.md` (runner capacity) and `docs/pull-requests.md` ("Auto-merge").
- No change to any token's permissions. The sweep uses the judge's permissions. It takes `pull-requests: read`, not
  write: it comments on nothing.
