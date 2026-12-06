## ADDED Requirements

### Requirement: A pull request's unit whose changed functions have no mutants has nothing to mutate

When a pull request run limits mutmut to a unit's changed functions and mutmut exits 1 after its stats pass, with no
mutant it generated matching those functions, the run SHALL count that unit as having nothing to mutate: it SHALL log
the unit and the reason, report no modules for it, and carry on to the next unit. It SHALL NOT depend on the wording of
mutmut's message. Any other mutmut failure SHALL still fail the run.

#### Scenario: A changed function has no mutable code

- **WHEN** a ready pull request's only change in a unit is a function whose body is `return None`, and mutmut exits 1
  for that unit after its stats pass, having generated no mutant of that function
- **THEN** the run's log names the unit and why, the report has no modules from it, the other units are mutated and
  reported, and the job succeeds

#### Scenario: Another failure

- **WHEN** mutmut exits 1 for a unit before its stats pass completes, or after it with a generated mutant matching the
  changed functions, or exits with another code
- **THEN** the run fails, naming the unit, as before

#### Scenario: mutmut's results can't be read

- **WHEN** mutmut exits 1 after its stats pass and a file of its generated mutants can't be read as mutmut 3.8.1 writes
  it
- **THEN** the run fails, naming the file
