## ADDED Requirements

### Requirement: A pull request's unit whose changed functions have no mutants has nothing to mutate

When a pull request run limits mutmut to a unit's changed functions and mutmut stops because none of them has a mutant,
recognised by mutmut's own message and exit code exactly, the run SHALL count that unit as having nothing to mutate:
it SHALL log the unit and the reason, report no modules for it, and carry on to the next unit. Any other mutmut failure
SHALL still fail the run.

#### Scenario: A changed function has no mutable code

- **WHEN** a ready pull request's only change in a unit is a function whose body is `return None`, and mutmut stops
  for that unit with its "Filtered for specific mutants, but nothing matches" message and exit 1
- **THEN** the run's log names the unit and why, the report has no modules from it, the other units are mutated and
  reported, and the job succeeds

#### Scenario: Another failure

- **WHEN** mutmut exits 1 for a unit without that message, or prints it with another exit code
- **THEN** the run fails, naming the unit, as before
