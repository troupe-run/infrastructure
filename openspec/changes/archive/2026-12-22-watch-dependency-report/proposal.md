# Proposal

## Why

Each repository's `.github/workflows/dependency-report.yml` (quality-gates design D8, #328, troupe-run/troupe#443,
troupe-run/website#132) audits its whole lock file every Monday at 04:23 UTC and keeps one "Dependency advisories"
issue. A pull request is blocked only by a high or critical advisory with a fix, so the weekly report is what surfaces
every other advisory. GitHub turns off a public repository's schedules after 60 days without activity. If it turned a
report off, advisories would go unreported, with nothing failing. The schedule watch exists to catch that
(infrastructure#329).

The watch reads a workflow that has never run on its schedule as stopped, so quality-gates' design left these entries
for after each report's first scheduled run. Each has now had three (2026-12-07, 12-14 and 12-21), and the latest in
each succeeded:

- infrastructure: run 50795557192, event `schedule`, began 2026-12-21T11:58:37Z, success;
- troupe: run 50796077511, event `schedule`, began 2026-12-21T12:01:41Z, success;
- website: run 50795073919, event `schedule`, began 2026-12-21T11:55:31Z, success.

## What Changes

- `scripts/watched-schedules.json` lists `dependency-report.yml` in infrastructure, troupe and website, each with an
  age limit of 8 days, the same as the other weekly entries (`links-weekly.yml`, `openspec-pin.yml`).
- The schedule-watch spec gains a scenario saying the three are watched, and the watch's tests check the declaration
  lists them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `schedule-watch`: the declaration also lists each repository's weekly dependency report, at 8 days.

## Impact

- `scripts/watched-schedules.json`, `scripts/tests/test_watch_schedules.py`, and the README's row for the watch.
- troupe is watched for the first time. The watch already reads other repositories (website) with the same token, and
  troupe is public, so nothing about access changes.
- Nothing under `tofu/` changes, so the plan should show no changes. The pull request is still planned, with the
  owner's approval: `scripts/plan_needed.py` plans any path not on its never-read list, and `scripts/` isn't on it.
