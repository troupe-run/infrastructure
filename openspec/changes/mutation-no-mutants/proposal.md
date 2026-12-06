# Proposal

## Why

A pull request's mutation report fails when every function it changed in a mutmut unit has no mutants (#496). On
troupe#677 one new method whose body is `return None` made mutmut 3.8.1 stop with "Filtered for specific mutants, but
nothing matches", `mutation_run.py` raised, and the report for the units that did run was lost after a 30-minute run.
The report's own rule is that only its failure to run fails it, and this is ordinary input. troupe#677 is held on it.

## What Changes

- In a pull request run (`--only`), when mutmut exits 1 for a unit after its stats pass, and none of the mutants it
  generated matches the unit's changed functions, `mutation_run.py` counts that unit as having nothing to mutate: it
  logs a line naming the unit and why, adds no modules for it, and goes on to the next unit.
- It's recognised from the files mutmut writes (its generated mutant names and its stats file), not from its message's
  wording, so a mutmut upgrade that rewords the message doesn't bring the failure back. Any other mutmut failure still
  fails the run.
- The scheduled run is unchanged: it passes mutmut no names, so mutmut never filters there.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mutation-testing`: an ADDED requirement says a pull request run counts a unit whose changed functions have no
  mutants as nothing to mutate, not a failed run.

## Impact

- `scripts/mutation_run.py` and its tests in `scripts/tests/`.
- `scripts/mutation_run.py` is a delivered file, so it reaches both `guard_targets`, troupe and website, with the next
  delivery. The plan shows one change to it per target. troupe#677 re-runs its report once troupe has it.
- No settings, workflow, report format or OpenTofu resource changes.
