## ADDED Requirements

### Requirement: A commit is refused for cheap reasons before the check runs
The commit hook SHALL judge every rule that needs no test run before it runs `scripts/check.py`, including the rules
that read the commit message, which it SHALL read from the message file git passes the hook. A commit one of them
refuses SHALL be refused without running the check, in seconds.

#### Scenario: A schema change under a type that releases nothing
- **WHEN** a contributor commits a change to a file under `protocol/schemas/` with the message
  `docs(protocol): describe the error codes`
- **THEN** the commit is refused under `schema-commit-type`, and no check runs

#### Scenario: A message that isn't a Conventional Commit
- **WHEN** a contributor commits staged work with the message `fixed stuff`
- **THEN** the commit is refused for its message, and no check runs

#### Scenario: Partial staging
- **WHEN** a contributor commits while a tracked file has an unstaged change the commit leaves out
- **THEN** the commit is refused under `commit-checks`, naming the file, and no check runs

#### Scenario: Every cheap rule passes
- **WHEN** a contributor commits staged work with a conforming message, on a branch with its change, leaving nothing
  out
- **THEN** the check runs after the message rules, and the commit is made if it passes

#### Scenario: A merge commit
- **WHEN** `git merge` makes a merge commit, which runs the message hook but not the pre-commit hook
- **THEN** the check runs for it after the message rules, as for any commit
