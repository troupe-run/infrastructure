## ADDED Requirements

### Requirement: A change is archived in its last implementation commit
`docs/development-workflow.md`, this repository's CLAUDE.md and `openspec/config.yaml`'s context SHALL say that,
once the review of the last push leaves nothing open, the change is archived into the last implementation commit
(amended, not a commit of its own) and lease-pushed before the pull request is marked ready. A finding on that push
SHALL be fixed in the commit it belongs to, leaving the archive in place.

#### Scenario: The review is clean
- **WHEN** the review of a draft's last push leaves no must-fix or decision open, following the workflow docs
- **THEN** the agent archives the change, amends the archive into the last commit, lease-pushes it, and marks the
  pull request ready once the review of that push is clean

#### Scenario: The archive push draws a finding
- **WHEN** the review of the push carrying the archive raises a must-fix in a file an earlier commit changed
- **THEN** the docs say to fold the fix into that commit, and the archive stays in the last commit

#### Scenario: The guard accepts the archive in the last commit
- **WHEN** a commit on branch `x` both changes code and moves the change `x`, every task ticked, into
  `openspec/changes/archive/`
- **THEN** no guard rule refuses it for holding both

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
