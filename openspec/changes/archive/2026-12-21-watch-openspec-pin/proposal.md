# Proposal

## Why

`.github/workflows/openspec-pin.yml` (#577, archived change `2026-12-15-openspec-2-4-1`) is what notices a new
OpenSpec release, because Dependabot doesn't read `OPENSPEC_VERSION` in `guard.yml`. It runs every Monday at 05:41 UTC.
GitHub turns off a public repository's schedules after 60 days without activity. If it turned this one off, the next
OpenSpec release would go unnoticed again, with nothing failing, which is the gap #577 closed. The schedule watch exists
to catch exactly that (infrastructure#582).

The watch reads a workflow that has never run on its schedule as stopped, so openspec-2-4-1's design D6 left the entry
for after the first scheduled run. That run has now happened: run 50811520310, event `schedule`, began
2026-12-21T13:30:09Z (7h49m after its slot, as every scheduled run in this repository was that morning), success.

## What Changes

- `scripts/watched-schedules.json` lists infrastructure's `openspec-pin.yml` with an age limit of 8 days, the same as
  the other weekly entry, website's `links-weekly.yml`.
- The schedule-watch spec gains a scenario saying it's watched, and the watch's tests check the declaration lists it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `schedule-watch`: the declaration also lists the weekly OpenSpec pin check, at 8 days.

## Impact

- `scripts/watched-schedules.json`, `scripts/tests/test_watch_schedules.py`.
- Nothing under `tofu/` changes, so the plan should show no changes. The pull request is still planned, with the
  owner's approval: `scripts/plan_needed.py` plans any path not on its never-read list, and `scripts/` isn't on it.
