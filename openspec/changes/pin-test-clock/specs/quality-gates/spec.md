## ADDED Requirements

### Requirement: A test's dates don't age past a window the code measures
A test in `scripts/tests/` SHALL NOT write a literal date that the code under test compares with the real clock: it
SHALL pass the clock in, or write the date relative to today. Every read of the wall clock in `scripts/` SHALL be
listed with how its tests control it, and a test run SHALL fail for a read that isn't listed, naming its file and
function, and for a listed read that's gone.

#### Scenario: A kept state's fill date is checked a month later
- **WHEN** the harvest test runs 40 days after it was written
- **THEN** its state's fill date is still a few days old, inside `full_refresh_days`, and the test passes

#### Scenario: A new script reads the clock
- **WHEN** a function in `scripts/` calls `datetime.now` and isn't listed
- **THEN** the test run fails, naming the file and function and saying to pass the clock in or to list how its
  tests control it

#### Scenario: A listed read is removed
- **WHEN** a listed function no longer reads the clock
- **THEN** the test run fails, naming the entry to remove
