# Proposal

## Why

GitHub starts this org's scheduled runs 6 to 8 hours late, and drops most runs of a frequent cron (#664). Measured
on 2026-12-24: auto-merge's 15-minute cron ran 32 of 672 slots in 7 days, with real gaps of 4 to 7 hours, and
`rerun-capacity.yml`'s hourly sweep had no scheduled run in any of the four repositories in the 4.5 hours after its
delivery. Two designs depend on a sub-daily clock that GitHub doesn't keep: the sweep, whose cron is its only clock
(#655), and auto-merge's backstop, which also paces the no-runner re-queue. The schedule watch can't see thinning:
`max_age_days: 1` passes with 4-hour gaps. And `tofu.yml`'s daily drift plan isn't watched at all.

## What Changes

The class is every scheduled workflow in the org. Each one's table row (what it backstops, what happens when it's
late or doesn't run) is in design.md, "Context". The fix is the same for each sub-daily one: the events it backs up
become its main clock, and its cron stays as a net for a quiet repository. The watch checks that the net is still
working, not that GitHub keeps time (COORDINATOR, 2026-12-24, option A).

- **The sweep also runs with the completion judge.** `rerun-capacity.yml`'s judge job, which already starts on
  every run that finishes without passing, runs the sweep as its second step, on the same runner. The sweep's own
  rules don't change: each run gets at least 30 minutes of rest, and the 24-hour bound holds. A busy repository
  sweeps often, and a quiet one falls back to the hourly cron. No new job asks for a runner during a capacity
  outage.
- **A sweep that finds a run already re-running isn't a failure**, so two sweeps at once don't turn each other red.
- **auto-merge starts when DCO finishes**, through `check_suite: completed` for the DCO App. In infrastructure,
  `auto-merge.yml` takes the event directly. In troupe and claude-plugins, the delivered `dependabot-dispatch.yml`
  takes it and starts auto-merge, as it does for CI. This part depends on a probe in
  `troupe-run/infra-probe-check-suite` showing that GitHub delivers the event for DCO's suite and that no event
  policy blocks it. If the probe shows otherwise, this part is dropped, the result goes in the design, and a
  follow-up issue names the gap.
- **The watch counts a frequent cron's runs.** A watched entry may set `min_runs_per_day`. The watch then reports a
  problem when fewer scheduled runs than that started in the last 24 hours. It's set to 2 for `auto-merge.yml` and
  for each `rerun-capacity.yml`, and is tuned in `scripts/watched-schedules.json`.
- **`tofu.yml` is watched**, with an age limit of 2 days.
- **No cron starts on the hour.** `tofu.yml` (`0 6`) and `schedules.yml` (`0 12`) move to odd minutes, since GitHub
  is busiest at the top of the hour.
- **The lateness is documented.** Daily and weekly crons run, but 6 to 8 hours late, so none may assume a time of
  day. Their age limits already absorb it.
- **Remaining gaps are filed, not lost.** Two cases are left to the cron and the next event:
  - a person resolving the last conversation, which no Actions event reports;
  - a Dependabot run that lost a job to capacity in a quiet repository, which the judge skips.

  Each gets a follow-up issue on the board.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runner-capacity`: the sweep also runs after each completion the judge judges, and a run already re-running isn't
  a failed re-run.
- `auto-merge`: the evaluator also runs when DCO's check suite completes, if the probe confirms it. The backstop
  requirement says what the cron is for once events are the main clock.
- `schedule-watch`: an entry's optional minimum of scheduled runs a day. `tofu.yml` is declared. The watch's own
  schedule isn't on the hour.

## Impact

- `.github/workflows/rerun-capacity.yml` (delivered): the judge job's sweep step.
- `scripts/runner_capacity_sweep.py` (delivered): "already running" is benign. Its docstring names both clocks.
- `.github/workflows/dependabot-dispatch.yml` (delivered): `check_suite` starts auto-merge, if the probe confirms it.
- A delivery writes these files to every target in `guard_targets` (`tofu/guard_delivery.tf`): troupe, website and
  claude-plugins. website requires no DCO, so its dispatcher's `check_suite` job never starts there.
- `.github/workflows/auto-merge.yml`: `check_suite`, if the probe confirms it.
- `.github/workflows/tofu.yml` and `.github/workflows/schedules.yml`: crons off the hour.
- `scripts/watch_schedules.py` and `scripts/watched-schedules.json`: `min_runs_per_day`, and `tofu.yml`.
- Tests: `scripts/tests/test_rerun_capacity_workflow.py`, `test_runner_capacity_sweep.py`,
  `test_auto_merge_workflow.py`, `test_dependabot_dispatch_workflow.py`, `automation_events.py`,
  `test_watch_schedules.py`, `test_schedules_workflow.py`, and a pin on `tofu.yml`'s cron (in `test_main_ci_workflow.py` or a new test).
- Docs: `docs/development-workflow.md` (runner capacity, scheduled workflows) and `docs/pull-requests.md`
  ("Auto-merge").
- No token gains a permission, and no environment changes. The tofu plan and apply approvals are untouched. Every
  new trigger runs the default branch's copy of its file and checks out no pull request's code.
- Follow-up issues on the board: one per remaining gap, plus one for `check_suite` if the probe drops it.
