# Proposal

## Why

When GitHub can't get a runner for one leg of a matrix, it cancels that leg, and then sometimes gives the jobs that
need the matrix `needs.<matrix>.result` = `abandoned`. GitHub's docs list only `success`, `failure`, `cancelled` and
`skipped` for that result. troupe's `check` refuses any other value, so it fails with "the legs' result `abandoned`
isn't one of success, failure, cancelled, skipped" instead of saying a leg had no runner. That happened in troupe#789's
merge-queue run 49677478414 (2026-12-16), and twice to troupe#889 this morning, in runs 50931727440 and 50935861235
(2026-12-22). Each time the merge queue dropped the pull request (#581).

In infrastructure, `guard tests` and `delivery preview` don't refuse the value. They fail on it with a generic line
that doesn't say what it means. The owner asked on 2026-12-22 for one fix covering every reader.

## What Changes

- `scripts/runner_capacity.py`, already delivered to every governed repository and already called by every
  aggregate check, holds the results GitHub is known to report to a job that needs another: the documented four plus
  `abandoned`. It also holds one sentence for a result that isn't a pass:
  - `cancelled` and `abandoned` both point at the leg the `legs` step named as "no runner (GitHub capacity)" and
    the next step it gave. For `abandoned`, the sentence also says what that word means.
  - `failure` points at each job's own check.
  - Any other value is refused as one GitHub isn't known to report, naming it.
- `guard tests` (`scripts/guard_tests_needed.py`) and `delivery preview` (`scripts/delivery_preview.py`) use that
  sentence instead of their own.
- `claude review completed` (`.github/workflows/claude-review.yml`, delivered) says the same of a review job whose
  result is `abandoned`. Its capacity steps also run when a needed job's result is `abandoned`. Today they run only
  for `failure` or `cancelled`, so a never-started review session behind an `abandoned` result wouldn't be named.
- What happens next doesn't change. The leg's own job still comes back `cancelled` from GitHub's API, with GitHub's
  "not acquired by Runner" annotation. The aggregate's capacity line still makes it a check that failed because of
  that leg. So `rerun-capacity` and auto-merge's re-queue treat an `abandoned` run as they treat a no-runner
  `cancelled` one, as they already did for troupe#789 and troupe#889.
- troupe's `scripts/check_result.py` isn't delivered. A troupe pull request moves it onto the delivered list and
  sentence after this change is applied: see design D5.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runner-capacity`: a check that judges other jobs knows GitHub's `abandoned` result and says what it means, as it
  does for a no-runner `cancelled`. It still refuses a result GitHub isn't known to report, naming it.

## Impact

- Code: `scripts/runner_capacity.py` (delivered), `scripts/guard_tests_needed.py`, `scripts/delivery_preview.py`,
  `.github/workflows/claude-review.yml` (delivered), and their tests. `docs/development-workflow.md`, "A job that
  never got a runner".
- Delivery: `scripts/runner_capacity.py` and `.github/workflows/claude-review.yml` change for every target in
  `guard_targets`: troupe, website and claude-plugins. The plan shows one change for each of the two files in each
  target. The delivery preview in this pull request's CI runs each target's check with them.
- No required check changes its name, and nothing that passes today fails. Only the wording of failures changes, and
  the capacity steps in `claude review completed` now also run for `abandoned`.
- Follow-up: troupe's `check_result.py` (design D5), in a troupe pull request once the apply has delivered the new
  `runner_capacity.py`.
