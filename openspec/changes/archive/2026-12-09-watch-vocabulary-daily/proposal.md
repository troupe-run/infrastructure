# Proposal

## Why

troupe-run/website#207 (for website#145) added `.github/workflows/vocabulary-daily.yml`: daily at 04:41 UTC, and by
hand, it compares the brand guide with troupe's glossary on troupe's `main` and keeps one "troupe's glossary has terms
the brand guide has no status for" issue on the board. Website's own vocabulary check now reads a pinned glossary, so
this run is the only thing that notices troupe's glossary moving ahead. GitHub turns off a public repository's
schedules after 60 days without activity; if it turned this one off, drift would go unreported with nothing failing.
The schedule watch exists to catch exactly that (infrastructure#532).

## What Changes

- `scripts/watched-schedules.json` lists website's `vocabulary-daily.yml` with an age limit of 2 days, as it lists
  `links-weekly.yml` (8 days) and infrastructure's daily jobs (2 days).
- The schedule-watch spec gains a scenario saying it's watched, and the watch's tests check the declaration lists it.
- README's row for the schedule watch, and the comment at the top of `.github/workflows/schedules.yml`, stop naming
  only website's link check as what's watched ("today, website's weekly link check"), which was already out of date.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `schedule-watch`: the declaration also lists website's daily vocabulary drift check, at 2 days.

## Impact

- `scripts/watched-schedules.json`, `scripts/tests/test_watch_schedules.py`, `README.md`,
  `.github/workflows/schedules.yml` (a comment only).
- Nothing under `tofu/` changes, so the plan should show no changes. The pull request is still planned, with the
  owner's approval: `scripts/plan_needed.py` plans any path not on its never-read list, and `scripts/` and
  `.github/workflows/` aren't on it.
- The watch reads a workflow that has never run on its schedule as stopped. `vocabulary-daily.yml` merged on
  2026-12-07 at 20:27 UTC and its first scheduled run is due 2026-12-08 04:41 UTC, so this change merges only after
  that run exists (design D2).
