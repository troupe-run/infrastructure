# Proposal

## Why

The 0.6.0 time sweep (#590) found troupe-run's background automation starting about 19,000 runs in 12 days, and
taking job slots that CI needs on the Free plan. Measured from the Actions API for 2026-12-04 to 12-15 (design,
"Measurements"), most of the jobs those runs started had nothing to do:

- **rerun-capacity** started its judge job 1,442 times and re-ran a run about 13 times. 1,052 of the runs it judged
  (73%) were auto-merge runs that GitHub cancelled because a newer auto-merge run replaced them in its concurrency
  group. Such a run has no jobs, so it can never have a job that never got a runner. Another 44 had failed at startup,
  which also leaves no jobs.
- **auto-merge** ran 3,305 times. It's started by each CI, `guard` and review run that completes, about 275 a day.
  975 of those completions (30%) can't change any verdict: a pull request's run that was cancelled or skipped, or a
  merge-queue run that passed or skipped. The 38 label changes that started it were all `dependencies`, a language
  label or `auto-merged`. Not one was `hold`, the only pull-request label it reads.
- **dependabot-dispatch** ran 3,505 times. Each of its 133 label-change runs in troupe, website and claude-plugins
  failed at startup, every one since 2026-12-03. In infrastructure, where it holds the file only as the source,
  its 1,089 runs were all skipped.
- **auto-merge's 15-minute backstop** ran 25 times, not about 1,150. Every scheduled workflow in the org starts hours
  late: `schedules.yml`, due at 12:00 UTC, started between 19:41 and 09:10. So the 15-minute cron gets about two
  runs a day. The gaps between auto-merge's judging runs reached 10 hours.

## What Changes

- **rerun-capacity doesn't judge an auto-merge run, or a run that failed at startup.** Its job's `if:` skips both
  before the job starts. Every other workflow is judged as it is now, under `workflows: ["*"]`.
- **auto-merge starts its judge job only for an event that can change a verdict.** It starts for a CI, `guard` or
  review run that passed or failed on a pull request or a push, and for a merge-queue run that didn't pass or skip,
  which is how a drop reaches the re-queue path. It doesn't start for a pull request's run that was cancelled or
  skipped, or for a merge-queue run that passed or skipped. For a label change it starts only when the label is
  `hold`. The schedule and `workflow_dispatch` always start it.
- **auto-merge's concurrency moves from the workflow to its job.** A run whose job is skipped then can't replace a
  pending run that would have judged.
- **The dispatcher starts auto-merge under the same rules**, in troupe, website and claude-plugins, so a skipped
  event takes no job there either. Its label path then runs only for `hold`.
- **The backstop stays as it is, a 15-minute cron, and the spec says what it can be relied on for.** GitHub's
  scheduler is late across the org, and no setting here changes that. Each case it covered is accounted for in the
  design, "The backstop": resolution by the review is followed by the review's run, which starts auto-merge. A
  merge-queue drop starts it through the merge-queue run. A conversation a person resolves, or a late DCO check, waits
  for the next event in any of the four repositories, a median of 1.2 minutes and at most 10 hours in the measured
  window, or for a scheduled run.
- **A before-and-after measurement.** The design records the method, and the issue gets the numbers for a day
  after the change lands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runner-capacity`: the re-run requirement's exceptions add auto-merge's runs and runs that failed at startup, and
  neither starts the job.
- `auto-merge`: "The evaluator runs on events and on a backstop" says which events start it, and that the backstop
  is best-effort. The skipped-run rule for concurrency gets its own requirement.
- `dependency-updates`: "The dispatcher starts auto-merge when a pull request changes state" uses the same events,
  and a label change only for `hold`.

## Impact

- `.github/workflows/rerun-capacity.yml` and `.github/workflows/dependabot-dispatch.yml`: guard files, delivered to
  each target in `guard_targets`, which today are troupe, website and claude-plugins. The plan shows one change per
  file per target.
- `.github/workflows/auto-merge.yml`: the job's `if:` and its concurrency, moved to the job. #584
  (`requeue-not-at-fault`) changes `scripts/auto_merge_requeue.py` and `docs/pull-requests.md`, but not this file. The
  only file both changes touch is `docs/pull-requests.md`'s "Auto-merge" section, along with the `auto-merge` spec,
  in different requirements.
- Tests: `scripts/tests/test_rerun_capacity_workflow.py`, `test_auto_merge_workflow.py` and
  `test_dependabot_dispatch_workflow.py`. Each one evaluates the new `if:`s against recorded events.
- Docs: `docs/pull-requests.md`, "Auto-merge", on what starts the evaluator and the backstop.
- No OpenTofu resource changes. A delivery plan is needed for the two guard files.
- Out of scope, filed separately: why the dispatcher's label-change runs fail at startup in the three targets. After
  this change only a `hold` change reaches that path.
