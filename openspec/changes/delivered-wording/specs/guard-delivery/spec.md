## ADDED Requirements

### Requirement: A target's tests build delivered wording from the delivered file
A receiving repository's own tests SHALL check what it owns: how it calls a delivered script, which case was hit,
and which of its values appear. Where a test needs a delivered sentence, it SHALL build the expected value from the
delivered file, through a constant it exports or a function called with the test's own inputs, never a copy of the
text. The exact wording SHALL be tested only in this repository.

#### Scenario: A delivery rewords a message a target checks
- **WHEN** this repository rewords the line `runner_capacity.py legs` prints for a leg that never got a runner, and
  troupe's test of its capacity step builds its expected line from the delivered script
- **THEN** troupe's delivery preview passes with the new wording

#### Scenario: A target passes the wrong value
- **WHEN** troupe's `ci.yml` passes the capacity step the wrong attempt, and its test builds the expected line from
  the delivered script with the attempt the run really had
- **THEN** troupe's test fails, because the printed line differs

#### Scenario: A target retypes a delivered constant
- **WHEN** a target's test needs `runner_capacity.py`'s capacity marker
- **THEN** it imports the constant rather than typing its text

### Requirement: A delivered script exports the sentences a target needs
A delivered script SHALL expose, as a public constant or function, each sentence a target's test needs that the
target can't get by calling one of its public functions with its own inputs. Its tests in this repository SHALL pin
that wording, so a rewording here changes one test here and none in a target.

#### Scenario: A sentence built inside a larger function
- **WHEN** a target's test needs the whole line `runner_capacity.py legs` prints, which `legs` builds as it runs
- **THEN** `runner_capacity.py` exports a function that builds that line from the job's name and the next step, and
  `legs` prints with it

#### Scenario: A sentence a public function already returns
- **WHEN** a target's test needs the problem `scripts/check-paths.toml` gets for an entry with a wildcard
- **THEN** it builds the expected text by parsing the same declaration with the delivered parser, and no new export
  is added
