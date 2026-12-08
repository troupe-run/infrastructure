# Spec Delta

## MODIFIED Requirements

### Requirement: Checks pass before a commit
A commit SHALL be refused unless the repository's full check (`scripts/check.py`) passes on the work being
committed. The exception: when the repository declares which paths need no check and which need only named scopes of
it, and every staged path is declared, the commit needs only what those paths need. What runs is announced.

#### Scenario: A failing check
- **WHEN** a contributor commits while a gate fails
- **THEN** the commit is refused and the message names the failing gate

#### Scenario: The check is never silent and never endless
- **WHEN** the check, or a scope of it, runs before a commit
- **THEN** it is announced before it starts, and its output appears as it runs
- **AND** if it is still running after a set timeout (default 30 minutes, defined in one place), it is stopped
  and the commit is refused with a message naming the timeout

#### Scenario: A passing check on a large change commits without an override
- **WHEN** a full check that passes takes longer than 10 minutes but less than the timeout
- **THEN** the commit goes ahead, with no override

#### Scenario: Only skipped paths are staged
- **WHEN** the repository's `scripts/check-paths.toml` skips `openspec/**`, and a commit stages only files under
  `openspec/`, including a change moved into `openspec/changes/archive/`
- **THEN** no check runs, and the commit goes ahead if the other commit rules are met
- **AND** the guard says the check was skipped, naming the skipped paths and `scripts/check-paths.toml`

#### Scenario: Only one scope's paths are staged
- **WHEN** the declaration has a scope `docs` covering `docs/**` and skips `openspec/**`, and a commit stages files
  under `docs/`, with or without files under `openspec/`
- **THEN** `scripts/check.py --scope docs` runs instead of the full check, and the guard says so

#### Scenario: Paths in two scopes are staged
- **WHEN** the declaration has scopes `api` and `docs`, and a commit stages a path in each
- **THEN** `scripts/check.py --scope api --scope docs` runs, with the names sorted, instead of the full check

#### Scenario: A path in two overlapping scopes is staged
- **WHEN** the declaration has a scope `blah` covering `path1/**` and `another/**`, and a scope `blech` covering
  `path1/**`, and a commit stages `path1/blah.py`
- **THEN** `scripts/check.py --scope blah --scope blech` runs

#### Scenario: A failing scope
- **WHEN** a scope runs before a commit and one of its gates fails
- **THEN** the commit is refused and the message names the failing gate

#### Scenario: A path the declaration doesn't name is staged
- **WHEN** a commit stages any path that is in neither the skip list nor a scope
- **THEN** the full check runs, as for any commit

#### Scenario: A file moved out of a read path
- **WHEN** the declaration skips `openspec/**`, and a commit moves a file from outside `openspec/` into it
- **THEN** the full check runs, because the file's old path counts as staged too

#### Scenario: No declaration
- **WHEN** the repository has no `scripts/check-paths.toml` staged, and a commit stages only files under `openspec/`
- **THEN** the full check runs, as for any commit

#### Scenario: The declaration itself is staged
- **WHEN** a commit stages `scripts/check-paths.toml`, whatever it declares
- **THEN** the full check runs

#### Scenario: A malformed declaration
- **WHEN** the staged `scripts/check-paths.toml` can't be parsed, has an unknown version, table or key, lists an
  entry that is neither an exact path nor a directory written `dir/**`, has an entry in the skip list that overlaps
  an entry in a scope, or names a scope outside `[a-z][a-z0-9_]*` or with a reserved name (`none`, `full`)
- **THEN** the commit is refused under `commit-checks`, and the message names the file, what's wrong with it and how
  to fix it

#### Scenario: Unstaged changes still refuse a skippable commit
- **WHEN** tracked files have unstaged changes, and the commit stages only skipped paths
- **THEN** the commit is refused for the unstaged changes, as before

## REMOVED Requirements

### Requirement: Overrides are granted by a person and recorded
**Reason**: Moved to the new `guard-overrides` capability with the override rules this change adds, which scope an
override to its worktree and branch (#535; a slice of #353, owner 2026-12-08). Its text there adds that scope.
**Migration**: None: the requirement continues in `guard-overrides`.
