# Tasks

## 1. The declaration

- [x] 1.1 Add a test, named for what it checks, that the declaration lists `dependency-report.yml` in infrastructure,
  troupe and website at 8 days (spec scenario "Each repository's weekly dependency report is watched"). Verify it
  fails before the entries are added.
  Done: `test_each_repository_s_weekly_dependency_report_is_watched_for_8_days`, one case per repository, failed for
  all three before the entries and passes after them.
- [x] 1.2 Add `{"repository": "<repo>", "workflow": "dependency-report.yml", "max_age_days": 8}` for infrastructure,
  troupe and website to `scripts/watched-schedules.json` (design D3), and say in the README's row for the watch that
  it now covers troupe too. Verify the test from 1.1 passes and the declaration loads
  (`uv run pytest scripts/tests/test_watch_schedules.py`). Done: 63 passed; the README row now reads "scheduled
  workflows in website, troupe and this repository".

## 2. Evidence

- [x] 2.1 Check each repository's latest scheduled run succeeded
  (`gh run list -R troupe-run/<repo> --workflow dependency-report.yml --event schedule -L 1`), run the watch locally
  (`uv run scripts/watch_schedules.py`), and record that it prints the three new entries as running on their schedule,
  and every other entry as before.
  Done: the latest scheduled runs are infrastructure 50795557192, troupe 50796077511 and website 50795073919, all
  event `schedule`, 2026-12-21, success (proposal). The watch, run locally at 2026-12-21T22:45Z, printed all nine
  entries, the three `dependency-report.yml` among them, as "running on its schedule", and "the tracking issue would
  be left as it is".
- [x] 2.2 Run the full check (`uv run scripts/check.py`), with the orchestrator's slot, and confirm the change touches
  no path OpenTofu reads (`git diff --name-only origin/main` lists nothing under `tofu/`).
  Done: on the working tree over 6e19af92 (the proposal), `uv run scripts/check.py` passed ("check: all gates
  passed"), and the diff lists nothing under `tofu/`. It still needs a plan: `scripts/plan_needed.py` plans
  `scripts/watched-schedules.json`, which isn't on its never-read list.

## Workflow follow-up

- Archive once the review is clean, amended into the implementation commit, then mark the pull request ready and ask
  the orchestrator to queue it once its plan is approved.
