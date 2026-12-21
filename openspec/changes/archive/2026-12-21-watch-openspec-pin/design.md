# Design

## Context

The watch reads each declared workflow's state and its latest run started by the schedule. It reports a problem when
the state isn't `active`, when there's no scheduled run, or when the latest one began more than the age limit ago
(spec: schedule-watch). It runs daily at 12:00 UTC from infrastructure's `main`. `openspec-pin.yml` runs on
`cron: "41 5 * * 1"` and by hand.

## Goals / Non-Goals

**Goals:** the weekly OpenSpec pin check is watched, with a test that fails if the entry goes.

**Non-Goals:** watching what the check finds. A pin behind npm leaves the run green and opens its own issue. A failed
run isn't a stopped schedule, and the watch doesn't read conclusions.

## Decisions

### D1. An age limit of 8 days

The workflow runs weekly. 8 days allows for one week plus GitHub's lateness, the same as `links-weekly.yml`, and the
issue (#582) names 8. Lateness is real: on 2026-12-21 every scheduled run in this repository started about 7.5 hours
after its slot (`mutation.yml` was due 03:23 and began 10:54; `dependency-report.yml` 04:23 and 11:58;
`openspec-pin.yml` 05:41 and 13:30). GitHub documents that the `schedule` event can be delayed under load, and that
queued runs can be dropped. A whole day of lateness still sits inside 8 days. A dropped week is reported on the ninth
day, which is the point.

Alternative: 15 days, allowing one dropped week. Rejected: no weekly entry has needed it, and it would leave a stopped
check unreported for two weeks.

### D2. Merged only after the first scheduled run

The watch reads "never ran on its schedule" as stopped, and a run by hand doesn't count (openspec-2-4-1 design D6). The
first scheduled run exists: 50811520310 (event `schedule`, 2026-12-21T13:30:09Z, success,
https://github.com/troupe-run/infrastructure/actions/runs/50811520310). So the entry can be added now without opening
a false "Scheduled workflows stopped running" issue. The local watch (which only reports, outside Actions) confirms it
before the pull request is marked ready.

## Risks / Trade-offs

- [Two weekly slots in a row are dropped] → the watch reports it on the ninth day. That's the watch doing its job, and
  the fix is the one its issue names (turn the workflow off and on again).
