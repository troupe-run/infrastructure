# Tasks

## 1. The declaration

- [x] 1.1 Add a test, named for what it checks, that the declaration lists infrastructure's `openspec-pin.yml` at 8 days
  (spec scenario "The weekly OpenSpec pin check is watched"). Verify it fails before the entry is added.
  Done: `test_the_weekly_openspec_pin_check_is_watched_for_8_days` failed before the entry and passes after it.
- [x] 1.2 Add `{"repository": "infrastructure", "workflow": "openspec-pin.yml", "max_age_days": 8}` to
  `scripts/watched-schedules.json`, after `auto-merge.yml`. Verify the test from 1.1 passes and the declaration loads
  (`uv run pytest scripts/tests/test_watch_schedules.py`). Done: 60 passed.

## 2. Evidence

- [x] 2.1 Run the watch locally (`uv run scripts/watch_schedules.py`) and record that it prints
  `infrastructure/openspec-pin.yml` as running on its schedule, and every other entry as before. Verify the scheduled
  run with `gh run list -R troupe-run/infrastructure --workflow openspec-pin.yml --event schedule -L 1`.
  Done: the first scheduled run is 50811520310 (event `schedule`, began 2026-12-21T13:30:09Z, success,
  https://github.com/troupe-run/infrastructure/actions/runs/50811520310). The watch, run locally at 13:35Z, printed all
  six entries, `infrastructure/openspec-pin.yml` among them, as "running on its schedule", and "the tracking issue
  would be left as it is".
- [x] 2.2 Run the full check (`uv run scripts/check.py`), with the orchestrator's slot, and confirm the change touches
  no path OpenTofu reads (`git diff --name-only origin/main` lists nothing under `tofu/`).
  Done: on 54fe3ba2, `uv run scripts/check.py` passed ("check: all gates passed"), and the diff lists nothing under
  `tofu/`. It still needs a plan: `scripts/plan_needed.py` plans `scripts/watched-schedules.json`, which isn't on its
  never-read list.

## Workflow follow-up

- Archive once the review is clean, amended into the implementation commit, then mark the pull request ready and ask
  the orchestrator to queue it once its plan is approved.
