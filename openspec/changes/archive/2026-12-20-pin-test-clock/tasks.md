# Tasks

## 1. Dates relative to today

- [x] 1.1 In `test_mutation_incremental.py`, write the harvest test's `filled_since` as today minus 2 days and the
  stale-refresh test's as today minus `full_refresh_days` plus one, today read in UTC as `mutation_run` reads it.
  Verify: main's copy of the file fails the harvest test today (`'2026-12-19' == '2026-11-20'`), and the edited
  file passes; the age each test writes is a fixed number of days from whatever today is.
- [x] 1.2 In `test_mutation_retest.py`'s `harvest` helper, write `filled_since` relative to today the same way, and
  assert the harvested state keeps it. Verify: the assertion fails with the old literal date and passes with the
  relative one.

## 2. The clock-read inventory

- [x] 2.1 Add `scripts/tests/test_clock_reads.py` (design D2), listing the six reads with their reasons. Verify:
  it passes; adding a `datetime.now` call to a scratch copy of a script's source makes it fail naming the file and
  function; removing an entry's read makes it fail naming the entry.

## 3. Check and evidence

- [x] 3.1 `uv run scripts/check.py` passes (the full scope, with the slot). Verify: its output, with
  `test_a_killed_runs_finished_results_are_harvested_from_disk` passing.
- [x] 3.2 The PR body lists each test fixed and each checked and left (design D3), and says the plan shows no change.

## Workflow follow-up

- After the merge: comment on #614 with the PR and the archived change; check #614 closed and its card Done.
