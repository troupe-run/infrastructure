# ci-paths Specification

## Purpose

Which paths a pull request's CI scopes its check and the guard's legs by: the pull request's whole diff, or, for a
push that changed only OpenSpec's files since a head CI passed, that push's own diff. What a scope runs is
`ci-checks`'s ("A change runs the checks its paths need"), and the pre-commit check's equivalent is `commit-checks`.

## Requirements

### Requirement: A ready pull request's OpenSpec-only push runs only what that push changed
When a ready pull request is updated, CI SHALL scope `check` and the guard's legs by the diff from the previous head
only when CI's workflow passed on that head for a pull request, the diff changes only paths under `openspec/`, and
the merge base with the base branch is unchanged. Otherwise, or when any of that can't be read, it SHALL scope by the
pull request's whole diff. The required checks SHALL still report.

#### Scenario: An archive amended into a ready pull request
- **WHEN** a ready pull request whose head passed CI is lease-pushed with the same commits plus its change archived
  and the specs synced
- **THEN** `check` runs only what the moved and synced paths need (in this repository, `scripts/check.py --scope
  openspec`), the guard's legs are skipped, and `check` and `guard tests` report success

#### Scenario: The push also changes code
- **WHEN** the push changes a path outside `openspec/` since the previous head
- **THEN** CI scopes by the pull request's whole diff, as for any update

#### Scenario: The push also rebases
- **WHEN** the push moves the pull request's merge base with its base branch
- **THEN** CI scopes by the pull request's whole diff

#### Scenario: The previous head didn't pass
- **WHEN** CI's run on the previous head failed, was cancelled, never ran (a draft), or can't be read
- **THEN** CI scopes by the pull request's whole diff

#### Scenario: Marking ready, opening or reopening
- **WHEN** a pull request is marked ready, opened or reopened
- **THEN** CI scopes by the pull request's whole diff

#### Scenario: The merge queue
- **WHEN** the merge queue tests a group holding that pull request
- **THEN** it runs everything, as for any group
