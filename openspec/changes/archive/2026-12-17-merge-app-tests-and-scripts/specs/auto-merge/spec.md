# Spec Delta

## ADDED Requirements

### Requirement: Test lines don't count toward the line limit
The line count SHALL leave out every file the config lists as a test, as it leaves out generated files and prose, and
test lines SHALL have no limit of their own (owner, 2026-12-17, #586). Test files SHALL still count toward the file
limit, and the complexity limits SHALL still apply to every source function the pull request adds or makes more
complex. The summary SHALL report the test lines beside the counted ones.

#### Scenario: Only tests, past the old limit
- **WHEN** a troupe pull request changes 1,442 lines of test files under `packages/troupe/tests/` and its OpenSpec
  change, and no source (troupe#735's shape)
- **THEN** its line count is 0, the summary reports the 1,442 test lines, and the size condition holds

#### Scenario: Source past the limit beside tests
- **WHEN** a pull request changes 2,347 lines of source and 287 lines of tests (troupe#771's shape)
- **THEN** it isn't queued, and the summary says 2347 > 800

#### Scenario: Tests don't lift the complexity limits
- **WHEN** a pull request changes 157 source lines and 499 test lines, and a source function it changes reaches
  complexity 16 (troupe#796's shape)
- **THEN** it isn't queued, and the summary says max complexity 16 > 15

#### Scenario: Test files count toward the file limit
- **WHEN** a pull request adds one test to each of 40 test files
- **THEN** it isn't queued for its 40 files (limit 30)

### Requirement: The config names test files and a repository's unprotected paths
`auto-merge.toml` SHALL name test files in a `tests` list among the defaults, covering each governed repository's test
layout, and MAY give a repository's table an `unprotected` list beside its `protected` one. An `unprotected` list in a
table with no `protected` list, or naming a literal path a default entry protects, SHALL fail the run, naming the key.

#### Scenario: The committed test patterns
- **WHEN** the config is read as delivered by this change
- **THEN** `packages/troupe/tests/unit/test_x.py`, `scripts/tests/test_x.py`, `tests/e2e/header.spec.ts` and
  `src/x.test.ts` are tests, and `packages/troupe/src/troupe/core/x.py` and `scripts/auto_merge.py` aren't

#### Scenario: Unprotected with nothing to lift
- **WHEN** a repository's table gives `unprotected` and no `protected`
- **THEN** the run fails, naming `unprotected`, and queues nothing

#### Scenario: Unprotecting a default entry's path
- **WHEN** infrastructure's `unprotected` lists `scripts/guard.py`, which a default entry protects
- **THEN** the run fails, naming `unprotected` and the default entry, and queues nothing

## REMOVED Requirements

### Requirement: Nothing protected changes
**Reason**: Moved, word for word, to the `auto-merge-protected` capability, to keep `auto-merge` under the size limit
(owner, 2026-12-17: split rather than raise).
**Migration**: None: the requirement is unchanged in `auto-merge-protected`.

### Requirement: claude-plugins protects what its plugins run and what its check trusts
**Reason**: Moved, word for word, to the `auto-merge-protected` capability, to keep `auto-merge` under the size limit
(owner, 2026-12-17: split rather than raise).
**Migration**: None: the requirement is unchanged in `auto-merge-protected`.

### Requirement: Release configuration is protected where release-please runs
**Reason**: Moved, word for word, to the `auto-merge-protected` capability, to keep `auto-merge` under the size limit
(owner, 2026-12-17: split rather than raise).
**Migration**: None: the requirement is unchanged in `auto-merge-protected`.
