# Proposal

Issue: #641.

## Why

The scheduled mutation run has been nightly since #378. #381 (PR #642) reworded the specs, docs, README, code comments
and the `test-quality` label to "the scheduled run", the spec's term, which includes a dispatch. The tests still call
it "weekly" in their identifiers, names, helpers, comments and docstrings, so a reader of a failing test is told about
a run that no longer exists. #381 left these to this change because they're a mechanical rename.

## What Changes

Tests only. Every rename keeps the test's body and assertions as they are.

- `scripts/tests/test_mutation_workflows.py`: the `WEEKLY` constant (the path to `.github/workflows/mutation.yml`)
  becomes `SCHEDULED`, beside the existing `PR`; `weekly_step()` becomes `scheduled_step()`; the two `weekly` locals
  become `scheduled`; the "# The weekly run" heading, the module docstring, a docstring and a comment say "scheduled";
  and the four tests named for it become `test_the_scheduled_run_runs_on_its_schedule_and_by_hand_only`,
  `test_the_scheduled_runs_repositories_are_the_lists`, `test_the_scheduled_run_is_watched_for_stopping` and
  `test_the_scheduled_run_keeps_its_readings_with_its_report_whatever_the_outcome`.
- `scripts/tests/test_mutation_incremental.py` and `scripts/tests/test_mutation_report.py`: the `weekly()` helper
  becomes `scheduled()`, the name `test_mutation_retest.py` already gives its own helper for the same run.
- `scripts/tests/test_mutation_run.py`: `test_a_weekly_run_has_the_weekly_budget` becomes
  `test_a_scheduled_run_has_the_scheduled_budget` (the budget is `budget_minutes`, the scheduled run's), and
  `test_a_weekly_stryker_run_mutates_the_settings_globs` becomes `test_a_scheduled_stryker_run_mutates_the_settings_globs`.
- `scripts/tests/test_mutation_issues.py`: the comment "a weekly report" says "a scheduled report".

What stays "weekly", because it is weekly or is a record: the dependency report, Dependabot's schedule, the OpenSpec
pin check, website's link check (`links-weekly.yml`) and its fixtures, the auto-merge fixtures
in `scripts/tests/fixtures/auto_merge/`, which record GitHub's responses at the time (`troupe-734.json` and
`troupe-735.json` quote the label's old description, `troupe-675.json` a review's text), and archived changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: no requirement changes, so the change sets `skip_specs: true`. The code has no "weekly" mode, key or function
(the budget keys are `budget_minutes` and `pr_budget_minutes`), so no script changes.

## Impact

- The five test files above. No test is delivered (`tofu/guard_delivery.tf` lists none), so no target changes and the
  plan shows no change.
- No spec, doc or other file cites the old test names, apart from archived changes, which stay as history.
