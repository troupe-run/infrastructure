# Tasks

## 1. The declaration

- [ ] 1.1 Add a test, named for what it checks, that the declaration lists `dependency-report.yml` in infrastructure,
  troupe and website at 8 days (spec scenario "Each repository's weekly dependency report is watched"). Verify it
  fails before the entries are added.
- [ ] 1.2 Add `{"repository": "<repo>", "workflow": "dependency-report.yml", "max_age_days": 8}` for infrastructure,
  troupe and website to `scripts/watched-schedules.json` (design D3). Verify the test from 1.1 passes and the
  declaration loads (`uv run pytest scripts/tests/test_watch_schedules.py`).

## 2. Evidence

- [ ] 2.1 Check each repository's latest scheduled run succeeded
  (`gh run list -R troupe-run/<repo> --workflow dependency-report.yml --event schedule -L 1`), run the watch locally
  (`uv run scripts/watch_schedules.py`), and record that it prints the three new entries as running on their schedule,
  and every other entry as before.
- [ ] 2.2 Run the full check (`uv run scripts/check.py`), with the orchestrator's slot, and confirm the change touches
  no path OpenTofu reads (`git diff --name-only origin/main` lists nothing under `tofu/`).

## Workflow follow-up

- Archive once the review is clean, amended into the implementation commit, then mark the pull request ready and ask
  the orchestrator to queue it once its plan is approved.
