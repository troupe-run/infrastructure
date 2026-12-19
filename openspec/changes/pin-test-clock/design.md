# Design

## Context

Six calls in `scripts/` read the wall clock (`datetime.now`, `date.today` and the like). `dependabot_issues.run` and
`watch_schedules.run` take `now` and read the clock only when none is passed; their tests always pass one.
`guard_claude` stamps `granted_at` and `used_at` on an override record and measures no age from them.
`mutation_run.harvest` and `mutation_run.state_run` read today with no way to pass it in, and compare a kept state's
`filled_since` with it.

## Goals / Non-Goals

**Goals:** the tests pass whatever day they run on; a new clock read is noticed when it's added.

**Non-Goals:** changing what any script does. Detecting a literal date compared with a clock the test passes in: that
never ages.

## Decisions

### D1: Dates relative to the real today, not a seam in mutation_run.py

The tests that run `mutation_run.main` write `filled_since` as today minus a few days (inside the window) or minus
`full_refresh_days` plus one (outside it), with today read the way `mutation_run` reads it (UTC). Alternative: a
`today()` function in `mutation_run.py` the tests pin. That's the cleaner seam, but `mutation_run.py` is delivered to
the repositories `scripts/mutation.json` lists (troupe), so it would mean a delivery and its plan approval for a fix
that changes no behaviour. Alternative: monkeypatching `run.datetime`. That replaces a standard module inside the code
under test, and couples the tests to how it spells the call.

A run that crosses midnight UTC between the test's read and the code's sees one more day of age. The in-window dates
sit days inside the window, so that can't move them across it.

### D2: An AST inventory of clock reads, each with how its tests control it

`test_clock_reads.py` parses every `scripts/*.py`, finds calls to `now`, `utcnow` or `today` on `datetime` or `date`,
and maps each to `(file, enclosing function)`. A dict in the test gives each pair's reason. The test fails for a read
not in the dict, naming the file, function and line, and the two ways to make its tests not age; and for an entry
with no read, so the list can't go stale. Alternative: scanning tests for literal dates. Most literal dates in the tests
are provenance in docstrings or values compared with a passed-in clock (D3), so that check would be all noise.
`time.time` and `time.monotonic` aren't counted: they time waits, which measure elapsed time, not a date's age.

### D3: The sweep of literal dates in scripts/tests/

Fixed: `test_mutation_incremental.py`'s harvest test (`2026-11-20`, the failure) and stale-refresh test
(`2026-01-01`, which only gets staler but now says what it means: over the window), and `test_mutation_retest.py`'s
`harvest` helper (`2026-11-20`, run through the real clock, aged, though no assertion reads it).

Checked and left, because the code compares them with a clock the test passes in, or with nothing:
- `test_mutation_state.py` and `test_mutation_retest.py`'s other dates: `restore`, `save` and `StateRun` get
  `today=TODAY`, a fixed date.
- `test_dependabot_issues.py` (`NOW`, `RELINK_NOW`) and `test_watch_schedules.py` (`LAST_RUN`): passed as `now`.
- `test_mutation_issues.py`'s `filled_since` and `merged_at`: text in a summary and a lookup, never aged.
- `test_auto_merge_requeue*.py`'s `createdAt`s, `test_guard_overrides.py`'s `granted_at`: compared with each other or
  stored, never with the clock.
- `test_mutation_workflows.py`'s journal lines, archive folder names (`openspec/changes/archive/2026-…`), and dates in
  docstrings and comments: names and provenance.

## Risks / Trade-offs

- [A clock read through an alias the AST walk doesn't know, such as `from datetime import datetime as dt`] → the walk
  matches the attribute name (`now`, `utcnow`, `today`) on any name bound to `datetime` or `date`, through imports
  as written in `scripts/`, and the inventory's own check that every entry still has a read shows the walk finds all
  six today.
