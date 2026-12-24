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

### Requirement: The guard flags a test that copies delivered wording
In a repository that receives the guard, the commit hook and the guard's GitHub check SHALL flag a test file, not
itself delivered, holding a string that shares a run of at least 5 words with a string in a delivered Python file,
unless the repository's own code holds that run's 4-word parts. Docstrings SHALL NOT count. Each flag SHALL name the
test's file and line, the copied words, the delivered file, and the name to import or call instead.

#### Scenario: A test copies a delivered sentence
- **WHEN** a contributor in troupe commits a test asserting `"the merge queue drops this entry, and auto-merge
  re-queues #608"` is in the output
- **THEN** the guard flags the test's file and line, the words copied, `scripts/runner_capacity.py`, and
  `runner_capacity.next_step` as the function to build the text from

#### Scenario: A test builds the text from the delivered script
- **WHEN** a test's expected line is `runner_capacity.leg_line(name, runner_capacity.next_step(leg, now))`
- **THEN** the rule doesn't flag it

#### Scenario: A short copy
- **WHEN** a test asserts `"if nothing else failed"`, 4 words from `runner_capacity.py`
- **THEN** the rule doesn't flag it

#### Scenario: A test checks the target's own words
- **WHEN** a troupe test asserts a sentence troupe's own `scripts/check.py` prints, and a delivered file happens to
  hold the same words
- **THEN** the rule doesn't flag it

#### Scenario: The source repository
- **WHEN** a contributor in this repository commits a test that pins `runner_capacity.py`'s wording
- **THEN** the rule doesn't apply, since nothing here is delivered

### Requirement: The delivered-wording rule warns until the targets are clean
Until every receiving repository's tests build delivered wording from the delivered files, the `delivered-wording`
rule SHALL warn and let the commit or check pass. Turning it to refusing SHALL be a change of its own, delivered once
the targets are clean.

#### Scenario: A commit touches a test that still copies wording
- **WHEN** the rule warns, and a contributor in website commits a change to `scripts/tests/test_ci_scope.py` while it
  still asserts a `ci_paths.py` sentence of at least 5 words
- **THEN** the commit is made, and the hook prints the rule's warning with what to import instead

#### Scenario: The check on a pull request that still copies wording
- **WHEN** the rule warns, and a troupe pull request changes a test that copies delivered wording
- **THEN** the `guard` check passes and its log shows the warning, naming the file and line
