## ADDED Requirements

### Requirement: A commit runs the size gate on every file it measures
This repository's `scripts/check-paths.toml` SHALL NOT skip a path the size gate measures: one its `[size] exclude`
doesn't match. A commit staging such a path, and nothing outside skipped paths and scopes, SHALL run the check's gates
for it, size included, and may narrow the tests. A test SHALL fail when a tracked file the size gate measures is in
`[skip]`.

#### Scenario: An archive commit grows a main spec past its ceiling
- **WHEN** a commit stages only files under `openspec/`, among them a main spec grown above its `[size.allow]` ceiling
- **THEN** the commit guard runs the check with the `openspec` scope, its size gate fails naming the spec, and the
  commit is refused

#### Scenario: A commit of OpenSpec files within their limits
- **WHEN** a commit stages only files under `openspec/`, each within its size limit
- **THEN** every gate runs, no test is tagged `openspec`, and the commit goes ahead

#### Scenario: A measured path is skipped
- **WHEN** `scripts/check-paths.toml` skips `openspec/**` and the size gate excludes only
  `openspec/changes/archive/**`
- **THEN** the test fails, naming a tracked main spec and the skip entry that covers it

### Requirement: A property test that starts processes has a measured deadline
A Hypothesis test in `scripts/tests/` whose examples start subprocesses SHALL NOT run on Hypothesis's default
deadline. It SHALL use one named deadline, set from measurements of such examples under load and giving them in a
comment, or none. A test run SHALL fail a Hypothesis test that starts a subprocess on the default deadline, naming the
deadline to use.

#### Scenario: An example is slow under load
- **WHEN** the force-push property test runs on a busy machine and one example's four `git` reads take 370 ms
- **THEN** the example is within the named deadline and the test passes

#### Scenario: A new property test runs git on the default deadline
- **WHEN** a Hypothesis test with no `deadline` setting starts a `git` subprocess in an example
- **THEN** that test fails, saying its examples start subprocesses and naming the deadline to set

#### Scenario: A property test that starts no process
- **WHEN** a Hypothesis test on the default deadline starts no subprocess
- **THEN** the deadline check doesn't fail it
