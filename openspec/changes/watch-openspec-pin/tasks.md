# Tasks

## 1. The declaration

- [ ] 1.1 Add a test, named for what it checks, that the declaration lists infrastructure's `openspec-pin.yml` at 8 days
  (spec scenario "The weekly OpenSpec pin check is watched"). Verify it fails before the entry is added.
- [ ] 1.2 Add `{"repository": "infrastructure", "workflow": "openspec-pin.yml", "max_age_days": 8}` to
  `scripts/watched-schedules.json`, after `auto-merge.yml`. Verify the test from 1.1 passes and the declaration loads
  (`uv run pytest scripts/tests/test_watch_schedules.py`).

## 2. Evidence

- [ ] 2.1 Run the watch locally (`uv run scripts/watch_schedules.py`) and record that it prints
  `infrastructure/openspec-pin.yml` as running on its schedule, and every other entry as before. Verify the scheduled
  run with `gh run list -R troupe-run/infrastructure --workflow openspec-pin.yml --event schedule -L 1`.
- [ ] 2.2 Run the full check (`uv run scripts/check.py`), with the orchestrator's slot, and confirm the change touches
  no path OpenTofu reads (`git diff --name-only origin/main` lists nothing under `tofu/`).

## Workflow follow-up

- Archive once the review is clean, amended into the implementation commit, then mark the pull request ready and ask
  the orchestrator to queue it once its plan is approved.
