# Proposal

Issue: #614.

## Why

`test_a_killed_runs_finished_results_are_harvested_from_disk` writes a kept mutation state with a literal
`filled_since` of 2026-11-20. `mutation_run.py`'s harvest compares that date with the real clock and refreshes a state
filled more than `full_refresh_days` (28) ago. From 2026-12-19 it does, so the test fails on `main` for every change and
the full check blocks every commit whose hook runs it (#613). Nothing stops the next literal date from doing the same.

## What Changes

- **The tests that drive the real clock write their dates relative to today**: the harvest test in
  `test_mutation_incremental.py` (the failing one), its stale-refresh neighbour, and the harvest helper in
  `test_mutation_retest.py`, which writes the same 2026-11-20 and has aged past the window too but asserts nothing
  about it yet (design D1).
- **A test lists every read of the wall clock in `scripts/`**, each with how the tests control it: the clock passed in,
  or dates written relative to today. A new read that isn't listed fails the test, naming the file and function, so a
  new read gets the same thought before its tests can age; a listed read that's gone fails too (design D2).
- No script changes. `mutation_run.py` is delivered to troupe, so a clock seam there would need a delivery for a
  test-only fix (design D1).

The sweep of `scripts/tests/` for other literal dates is in design D3: every other one is either compared with a clock
the test passes in, or never compared with a clock at all.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `quality-gates`: a test's dates can't age past a window the code measures against the real clock, and every
  wall-clock read in the scripts is listed with how its tests control it.

## Impact

- `scripts/tests/test_mutation_incremental.py`, `scripts/tests/test_mutation_retest.py`, and a new
  `scripts/tests/test_clock_reads.py`. None is delivered (`tofu/guard_delivery.tf` lists no test), so no target
  changes and the plan shows no change.
