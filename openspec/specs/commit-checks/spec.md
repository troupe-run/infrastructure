# commit-checks Specification

## Purpose

What the commit check runs: when it may run only what the staged paths need, rather than the full check, and
how it knows the commit it builds on was checked. The declaration of paths and scopes is `development-workflow`'s
("Checks pass before a commit"); what a pull request's CI scopes by is `ci-paths`.

## Requirements

### Requirement: The commit check scopes by staged paths only from a checked HEAD
The pre-commit check SHALL narrow by staged paths only when HEAD's tree is known checked: recorded by an earlier
check that passed or was skipped, in this clone, or HEAD is on `origin/main`. Otherwise, or when the record or
`origin/main` can't be read, the full check SHALL run. Each passing or skipped check SHALL record the tree it
judged.

#### Scenario: An archive amended onto a checked commit
- **WHEN** the last commit passed its check, and the change is archived into it with `git commit --amend`, staging
  only paths under `openspec/`
- **THEN** only what those paths need runs (in this repository, `scripts/check.py --scope openspec`), and the guard
  says so

#### Scenario: A commit after a rebase
- **WHEN** a branch is rebased onto a newer `main`, so HEAD's tree was never checked, and the next commit stages only
  paths under `openspec/`
- **THEN** the full check runs, and the guard says HEAD's tree isn't known checked

#### Scenario: The first commit on a new branch
- **WHEN** a branch starts at `origin/main`'s tip and its first commit stages only `docs/` paths
- **THEN** only the `docs` scope runs

#### Scenario: The record can't be read
- **WHEN** the checked-tree record is missing, unreadable or malformed, and HEAD isn't on `origin/main`
- **THEN** the full check runs

#### Scenario: A commit its check never judged
- **WHEN** HEAD was made without the pre-commit check passing (its check failed and an owner override let it through,
  or a rebase replayed it)
- **THEN** its tree isn't recorded, so the next commit on top of it runs the full check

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

### Requirement: A repository may declare what a comment-only Python change runs
A declaration MAY name, in a `[comments]` table, declared scopes a comment-only change runs. A staged `.py` file
SHALL count as comment-only only when its Python tokens, `#` comments and blank lines aside, equal its version at
HEAD, and no comment that steers a tool changed. Each such file not skipped SHALL run those scopes in place of its
path's. With no table, nothing SHALL change.

#### Scenario: Only comments change in a file with no scope
- **WHEN** the declaration has `[comments] scopes = ["gates"]` and a scope `gates`, and a commit changes only `#`
  comments in `src/core.py`, which no group names
- **THEN** `scripts/check.py --scope gates` runs instead of the full check, and the guard says so

#### Scenario: A docstring changes
- **WHEN** the declaration has a `[comments]` table, and a commit changes a docstring in `src/core.py`
- **THEN** the full check runs, because a docstring is a string the program can read

#### Scenario: A comment that steers a tool changes
- **WHEN** the declaration has a `[comments]` table, and a commit adds or changes a `# type: ignore`, `# noqa`,
  `# pragma`, `# mypy:` or `# fmt:` comment, an encoding line or a shebang in `src/core.py`
- **THEN** the full check runs

#### Scenario: A new, deleted or unreadable file
- **WHEN** the declaration has a `[comments]` table, and a commit adds or deletes `src/new.py`, or stages a
  `src/core.py` that Python can't tokenize, at HEAD or staged
- **THEN** the full check runs

#### Scenario: Code changes alongside comments
- **WHEN** the declaration has a `[comments]` table, and a commit changes a comment and one line of code in
  `src/core.py`
- **THEN** the full check runs

#### Scenario: A comment-only file the declaration skips
- **WHEN** the declaration skips `tools/**` and has a `[comments]` table, and a commit changes only comments in
  `tools/run.py`
- **THEN** no check runs, as for any skipped path

#### Scenario: A comment-only file and a path in another scope
- **WHEN** the declaration has `[comments] scopes = ["gates"]` and a scope `docs` covering `docs/**`, and a commit
  changes only comments in `src/core.py` and a file under `docs/`
- **THEN** `scripts/check.py --scope docs --scope gates` runs

#### Scenario: No comments table
- **WHEN** the declaration has no `[comments]` table, and a commit changes only comments in `src/core.py`, which no
  group names
- **THEN** the full check runs, as before

#### Scenario: A malformed comments table
- **WHEN** the `[comments]` table has a key other than `scopes`, or `scopes` is missing, empty, not a list of
  strings, or names a scope the declaration doesn't declare
- **THEN** the commit is refused under `commit-checks`, naming the file, the problem and the fix

### Requirement: CI judges comment-only changes from a base
Given a base revision, CI's check-scope SHALL judge comment-only files against the base's merge base with the
checked-out head, as the commit hook judges them against HEAD. Without a base, or when the merge base can't be read,
no file SHALL count as comment-only.

#### Scenario: A comment-only pull request
- **WHEN** CI asks with `--base` set to the pull request's base, and the pull request changes only comments in a
  `.py` file no group names, in a repository whose declaration has a `[comments]` table
- **THEN** it answers the `[comments]` scopes, not the full check

#### Scenario: No base given
- **WHEN** CI asks without `--base`, for the same change
- **THEN** it answers the full check
