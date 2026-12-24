## ADDED Requirements

### Requirement: The guard flags a test that copies delivered wording
In a repository that receives the guard, the commit hook and the guard's GitHub check SHALL flag a test file, not
itself delivered, holding a string that shares a run of at least 4 words with a string in a delivered Python file,
unless the repository's own code holds that run too. Docstrings SHALL NOT count. Each flag SHALL name the test's file
and line, the copied words, the delivered file, and the name to import or call instead.

#### Scenario: A test copies a delivered sentence
- **WHEN** a contributor in troupe commits a test asserting `"the merge queue drops this entry, and auto-merge
  re-queues #608"` is in the output
- **THEN** the guard flags the test's file and line, the words copied, `scripts/runner_capacity.py`, and
  `runner_capacity.next_step` as the function to build the text from

#### Scenario: A test builds the text from the delivered script
- **WHEN** a test's expected line is `runner_capacity.leg_line(name, runner_capacity.next_step(leg, now))`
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
  still asserts a `ci_paths.py` sentence of at least 4 words
- **THEN** the commit is made, and the hook prints the rule's warning with what to import instead

#### Scenario: The check on a pull request that still copies wording
- **WHEN** the rule warns, and a troupe pull request changes a test that copies delivered wording
- **THEN** the `guard` check passes and its log shows the warning, naming the file and line
