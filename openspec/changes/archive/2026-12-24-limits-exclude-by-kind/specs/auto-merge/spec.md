# Spec Delta

## MODIFIED Requirements

### Requirement: Generated files and prose don't count toward the line limit
The line count SHALL leave out generated data and prose, as the config lists them by kind: a lock or state file
beside the file that owns it, the data files in a `fixtures/` folder, Markdown, and `openspec/`'s YAML. A file of any
other kind SHALL count, whatever its folder. The file count SHALL leave out only the generated files. Complexity SHALL
be measured on non-test source files in the config's languages.

#### Scenario: A lock file
- **WHEN** a pull request changes 3,000 lines of `uv.lock`, beside the `pyproject.toml` that owns it, and 100 lines
  of code
- **THEN** it counts 100 changed lines

#### Scenario: A long design
- **WHEN** a pull request adds a 600-line `design.md` and 200 lines of code
- **THEN** it counts 200 changed lines

#### Scenario: Fixture data
- **WHEN** a pull request adds a 2,000-line `tests/fixtures/milestones.json` and 100 lines of code
- **THEN** it counts 100 changed lines and 1 file

#### Scenario: Code in a fixtures folder
- **WHEN** a pull request adds 900 lines of `fixtures/hooks/check.py`, outside any test folder
- **THEN** it isn't queued, and the summary says 900 > 800

#### Scenario: Code under openspec or docs
- **WHEN** a pull request adds a 300-line `openspec/changes/x/split_tests.py` and a 600-line `docs/build.py`
- **THEN** it counts 900 changed lines, and isn't queued

#### Scenario: A lock file away from its owner
- **WHEN** a pull request adds a 900-line `scripts/x/uv.lock`, and `scripts/x/` holds no `pyproject.toml` at its head
- **THEN** it counts 900 changed lines, and isn't queued

#### Scenario: A deleted lock file
- **WHEN** a pull request deletes a package's `pyproject.toml` and its 3,000-line `uv.lock`
- **THEN** the lock file is left out, since its owner was beside it at the base

#### Scenario: A lock file changed while its owner is deleted
- **WHEN** a pull request deletes `packages/a/pyproject.toml` and changes 900 lines of `packages/a/uv.lock`
- **THEN** the lock file counts, since its owner isn't beside it at the head, and it isn't queued

### Requirement: The rule's settings live in one config file
The protected list, the line and file exclusions, the lock files and their owners, the five limits and the Dependabot
path's settings SHALL be read from `auto-merge.toml` in infrastructure, per repository where they vary, and from
nowhere else. An unknown key, a wrong type, a missing repository, a negative limit, an unknown update type or an
exclusion glob that names no kind SHALL fail the run, naming the key.

#### Scenario: A misspelt limit
- **WHEN** the config has `max_line = 800` instead of `max_lines`
- **THEN** the run fails, naming `max_line` and the valid keys, and queues nothing

#### Scenario: Default limits
- **WHEN** the config is read as delivered by this change
- **THEN** each repository's limits are 800 lines, 1,600 test lines, 30 files, complexity 15 and an increase of 40

#### Scenario: The Dependabot settings
- **WHEN** the config is read as delivered by this change
- **THEN** Dependabot's minor and patch updates qualify, majors don't, and its manifests are `pyproject.toml` and
  `package.json` with the lockfiles `uv.lock` and `package-lock.json`, and its Actions files are
  `.github/workflows/*.yml` and `.github/workflows/*.yaml`

#### Scenario: The re-runners
- **WHEN** the config is read as delivered by this change
- **THEN** the org's own re-runners are `github-actions[bot]`

#### Scenario: An unknown update type
- **WHEN** the config's Dependabot update types list `breaking`
- **THEN** the run fails, naming the key and the valid types, and queues nothing

#### Scenario: An exclusion that names no kind
- **WHEN** the config's `generated` or `prose` list holds `**/fixtures/**`, `docs/*` or `**/test_*`
- **THEN** the run fails, naming the key and the glob, saying an exclusion names a suffix or a file name, and queues
  nothing

#### Scenario: The lock files and their owners
- **WHEN** the config is read as delivered by this change
- **THEN** `uv.lock` is owned by `pyproject.toml`, `package-lock.json` by `package.json`, and `.terraform.lock.hcl`
  and `terraform.tfstate` by any `*.tf` file, each in the same folder, and these are the review's skip list's pairs

### Requirement: Test lines don't count toward the line limit
The line count SHALL leave out every file the config lists as a test, as it leaves out generated files and prose.
Test lines SHALL have a limit of their own, `max_test_lines` (owner, 2026-12-24, #651, revisiting #586's "no cap" of
2026-12-17). Test files SHALL still count toward the file limit, and the complexity limits SHALL still apply to every
source function the pull request adds or makes more complex. The summary SHALL report the test lines and their limit.

#### Scenario: Only tests, past the old limit
- **WHEN** a troupe pull request changes 1,442 lines of test files under `packages/troupe/tests/` and its OpenSpec
  change, and no source (troupe#735's shape)
- **THEN** its line count is 0, the summary reports 1,442 of 1,600 test lines, and the size condition holds

#### Scenario: Tests past their own limit
- **WHEN** a pull request changes 500 lines of source and 1,700 lines of tests
- **THEN** it isn't queued, and the summary says test lines 1700 > 1600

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
