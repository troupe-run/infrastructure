# Design

## Context

The watch reads each declared workflow's state and its latest run started by the schedule, and reports a problem when
the state isn't `active`, when there's no scheduled run, or when the latest one began more than the age limit ago
(spec: schedule-watch). It runs daily at 12:00 UTC from infrastructure's `main`.

## Goals / Non-Goals

**Goals:** website's daily vocabulary drift check is watched, with a test that fails if the entry goes.

**Non-Goals:** watching what the check finds. Drift leaves its run green and opens its own issue; a failed run isn't a
stopped schedule, and the watch doesn't read conclusions.

## Decisions

### D1. An age limit of 2 days

The workflow runs daily at 04:41 UTC. GitHub's scheduled runs often start late, and sometimes skip a slot under load,
so 1 day would report a schedule that's only late. 2 days allows one missed day, the same as infrastructure's own
daily `dependabot-issues.yml` and `mutation.yml`, and the issue (#532) names 2. `auto-merge.yml` has 1 only because
it runs many times a day.

### D2. Merge only after the first scheduled run

The watch reads "never ran on its schedule" as stopped, and a run by hand doesn't count. Merged before website's first
scheduled run, the next watch run would open "Scheduled workflows stopped running" for a schedule that hasn't had its
first chance (the same reason `dependency-report.yml` joined later, 85beaf53). So the pull request is marked ready only
once `gh api 'repos/troupe-run/website/actions/workflows/vocabulary-daily.yml/runs?event=schedule&per_page=1'` shows a
run, and the local watch (which only reports, outside Actions) prints the entry as fine. The first slot is
2026-12-08 04:41 UTC, before the watch's 12:00 UTC run, so the wait is hours.

Alternative: merge now and let a stray issue open and close itself. Rejected: it puts a false alarm on the board.

## Risks / Trade-offs

- [The first scheduled run is skipped or very late] → the pull request waits; nothing is marked ready until the run
  exists.
