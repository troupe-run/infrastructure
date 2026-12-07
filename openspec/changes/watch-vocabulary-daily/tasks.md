# Tasks

## 1. The declaration

- [x] 1.1 Add a test, named for what it checks, that the declaration lists website's `vocabulary-daily.yml` at 2 days
  (spec scenario "website's daily vocabulary drift check is watched"). Verify it fails before the entry is added. Done: `test_website_s_vocabulary_drift_check_is_watched_for_2_days`
  failed before the entry and passes after it.
- [x] 1.2 Add `{"repository": "website", "workflow": "vocabulary-daily.yml", "max_age_days": 2}` to
  `scripts/watched-schedules.json`, after `links-weekly.yml`. Verify the test from 1.1 passes and the declaration
  loads (`uv run pytest scripts/tests/test_watch_schedules.py`). Done: 59 passed.

## 2. The docs

- [x] 2.1 In README's schedule-watch row and the comment at the top of `.github/workflows/schedules.yml`, replace
  "today, website's weekly link check" with wording that doesn't list the entries, so it can't go stale again. Verify
  with `grep -rn "today, website" README.md .github/workflows/schedules.yml` finding nothing.
  Done: both now say "website's scheduled checks" and this repository's; the grep finds nothing.

## 3. Evidence

- [ ] 3.1 Once website's first scheduled run of `vocabulary-daily.yml` exists (design D2), run the watch locally
  (`uv run scripts/watch_schedules.py`) and record that it prints `website/vocabulary-daily.yml` as fine and every
  other entry as before. Verify the scheduled run with
  `gh api 'repos/troupe-run/website/actions/workflows/vocabulary-daily.yml/runs?event=schedule&per_page=1'`.
- [ ] 3.2 Run the full check (`uv run scripts/check.py`) and confirm the change touches no path OpenTofu reads
  (`git diff --name-only origin/main` lists nothing under `tofu/`).

## Workflow follow-up

- Mark the pull request ready only after 3.1, archive before the review is clean, then ask the orchestrator to queue.
