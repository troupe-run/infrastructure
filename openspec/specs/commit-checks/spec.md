# commit-checks Specification

## Purpose

What the pre-commit check runs: when it may run only what the staged paths need, rather than the full check, and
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
