# Spec Delta

## MODIFIED Requirements

### Requirement: Every commit is a person's and the head was pushed by the author
A pull request off the Dependabot path SHALL qualify only when no commit it adds is authored or committed by a bot
account, and every workflow run GitHub started for its head from a pull request event was started by the pull
request's author, a re-run by one of the org's own re-runners aside. A commit or a run whose author, committer or
actor can't be read, or a head with no such run, SHALL fail the condition.

#### Scenario: A commit from the merge App
- **WHEN** a commit on the pull request's branch was committed by `troupe-run-merge[bot]`
- **THEN** it isn't queued, whatever else holds

#### Scenario: A commit authored by another bot
- **WHEN** a commit was authored by `dependabot[bot]` on a person's pull request
- **THEN** it isn't queued

#### Scenario: Someone else pushed the head
- **WHEN** the pull request's author is A, and its head's `pull_request` runs were started by B
- **THEN** it isn't queued

#### Scenario: The pusher can't be read
- **WHEN** listing the head's workflow runs fails, or finds none from a pull request event
- **THEN** it isn't queued, and the run's summary says the pusher couldn't be read

### Requirement: The rule's settings live in one config file
The protected list, the line and file exclusions, the four limits and the Dependabot path's settings SHALL be read
from `auto-merge.toml` in infrastructure, per repository where they vary, and from nowhere else. An unknown key, a
wrong type, a missing repository, a negative limit or an unknown update type SHALL fail the run, naming the key.

#### Scenario: A misspelt limit
- **WHEN** the config has `max_line = 800` instead of `max_lines`
- **THEN** the run fails, naming `max_line` and the valid keys, and queues nothing

#### Scenario: Default limits
- **WHEN** the config is read as delivered by this change
- **THEN** each repository's limits are 800 lines, 30 files, complexity 15 and an increase of 40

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

## ADDED Requirements

### Requirement: A re-run by the org's own automation isn't a push
A workflow run for the head SHALL count as started by its actor when it is a re-run (its attempt is past the first),
its actor is the account the path requires, and its triggering actor is an account the config lists as one of the
org's own re-runners. A re-run uses the same head and event, so it changes nothing that's merged. A first attempt, or
a re-run by anyone else, SHALL be judged by its triggering actor as before (owner, 2026-12-16, #585).

#### Scenario: A check re-run by rerun-capacity
- **WHEN** troupe#734's CI run, started by its author, was re-run by `github-actions[bot]` on its second attempt,
  and every other condition holds
- **THEN** it's queued

#### Scenario: A push by someone else
- **WHEN** a run for the head has the owner as its actor on a pull request someone else opened
- **THEN** it isn't queued, whoever re-ran it

#### Scenario: A first attempt triggered by a re-runner
- **WHEN** a run's first attempt has `github-actions[bot]` as its triggering actor
- **THEN** it isn't queued

#### Scenario: A re-run by a person
- **WHEN** the owner re-runs a check on another person's pull request
- **THEN** it isn't queued

## REMOVED Requirements

### Requirement: A Dependabot pull request is judged on the Dependabot path
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: On the Dependabot path every commit is Dependabot's and GitHub-signed
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: On the Dependabot path the head's runs were started by Dependabot
**Reason**: Moved to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit), with this change's edits (#585, #588).
**Migration**: None: `auto-merge-dependabot` holds it, edited as this change says.

### Requirement: On the Dependabot path only a minor or patch update qualifies
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: A 0.y version's minor number counts as minor
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: On the Dependabot path only dependency versions change
**Reason**: Moved to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit), with this change's edits (#585, #588).
**Migration**: None: `auto-merge-dependabot` holds it, edited as this change says.

### Requirement: On the Dependabot path the diff check replaces Claude's review
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: On the Dependabot path a version-only manifest isn't protected by a manifest entry
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: An update Dependabot gives no update type for is judged from its versions
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.

### Requirement: A pyproject's build requirements are a dependency list
**Reason**: Moved, word for word, to the `auto-merge-dependabot` capability (owner, 2026-12-17, to keep `auto-merge` under the size limit).
**Migration**: None: the requirement is unchanged in `auto-merge-dependabot`.
