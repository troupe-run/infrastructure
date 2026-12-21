# Design

## Context

The watch reads each declared workflow's state and its latest run started by the schedule. It reports a problem when
the state isn't `active`, when there's no scheduled run, or when the latest one began more than the age limit ago
(spec: schedule-watch). It runs daily at 12:00 UTC from infrastructure's `main`. Each repository's
`dependency-report.yml` runs on `cron: "23 4 * * 1"` and by hand.

## Goals / Non-Goals

**Goals:** the three weekly dependency reports are watched, with a test that fails if an entry goes.

**Non-Goals:** watching what the reports find. Advisories leave the run green and go in the report's own issue. A
failed run isn't a stopped schedule, and the watch doesn't read conclusions.

## Decisions

### D1. An age limit of 8 days

The reports run weekly. 8 days allows for one week plus GitHub's lateness, the same as `links-weekly.yml` and
`openspec-pin.yml`, and the issue (#329) names 8. Lateness is real: the 2026-12-21 runs, due 04:23, began between
11:55 and 12:01, about 7.5 hours late, and the 2026-12-14 runs about 16.7 hours late (21:01 to 21:14). A day of
lateness still sits inside 8 days. A dropped week is reported on the ninth day, which is the point.

Alternative: 15 days, allowing one dropped week. Rejected for the same reason as watch-openspec-pin design D1: no
weekly entry has needed it, and it would leave a stopped report unreported for two weeks.

### D2. One entry per repository, all three in one pull request

The issue asks for one pull request after the last first run. Each repository's entry is independent data, so one
change carries all three. Each was added only after checking its latest scheduled run succeeded (proposal), so none
opens a false "Scheduled workflows stopped running" issue.

### D3. Entries go after the existing ones for the same repository

website's goes after `vocabulary-daily.yml`, infrastructure's after `openspec-pin.yml`, and troupe's, the first for
that repository, at the end. The order has no meaning to the watch; grouping by repository keeps the file readable.

### D4. Not watched: infrastructure's `tofu.yml`

Turning it off by hand also stops every plan and apply after a merge, which the owner sees at the next merge;
inactivity pauses the watch along with it (owner, 2026-12-22). This replaces watch-website-link-check design D2's
reason, which no longer matched the other infrastructure entries: each of them is watched only for being turned off
by hand, and has no second sign like a missing apply. `schedules.yml`, the watch itself, stays unwatched too: if it's
off, nothing reports.

## Risks / Trade-offs

- [Two weekly slots in a row are dropped] → the watch reports it on the ninth day. That's the watch doing its job, and
  the fix is the one its issue names (turn the workflow off and on again).
- [infrastructure's entry can't catch inactivity in infrastructure] → as for every infrastructure entry, inactivity
  pauses the watch with it (watch-website-link-check design D2). The entry still catches the workflow being turned off
  by hand, as the other infrastructure entries do.
