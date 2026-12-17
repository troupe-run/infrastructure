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

### Requirement: On the Dependabot path the head's runs were started by Dependabot
On the Dependabot path, a pull request SHALL qualify only when every workflow run GitHub started for its head from a
pull request event was started by an account the config lists for Dependabot's pull requests, as both its actor and
its triggering actor, a re-run by one of the org's own re-runners aside. This replaces "the head was pushed by the
author" on that path only. A head with no such run, or runs that can't be listed, SHALL fail the condition.

#### Scenario: Dependabot and the issue-linking App
- **WHEN** the head's runs were started by `dependabot[bot]` and `troupe-run-dependabot[bot]`
- **THEN** the condition holds

#### Scenario: Someone else started a run
- **WHEN** one of the head's runs was started by the owner
- **THEN** it isn't queued

### Requirement: On the Dependabot path only dependency versions change
On the Dependabot path, a pull request SHALL qualify only when every file it changes is a dependency manifest, a
lockfile or an Actions file the config lists, and each manifest's only change, read by parsing both its versions, is
the version specifier of a dependency the metadata names. Any other change to a manifest SHALL fail the condition.

#### Scenario: A version specifier in a root manifest
- **WHEN** infrastructure#440 changes `coverage>=7.17.3` to `coverage>=7.17.5` in the root `pyproject.toml`, and
  `uv.lock`
- **THEN** the condition holds

#### Scenario: A tool setting changed too
- **WHEN** a Dependabot pull request's `pyproject.toml` also changes a `[tool.ruff]` setting
- **THEN** it isn't queued

#### Scenario: A dependency added
- **WHEN** a manifest gains a dependency the metadata doesn't name, or loses one
- **THEN** it isn't queued

#### Scenario: A source instead of a version
- **WHEN** a `package.json` dependency's value changes from a version range to a git URL
- **THEN** it isn't queued

#### Scenario: An Actions update
- **WHEN** Dependabot updates `astral-sh/setup-uv` in `.github/workflows/ci.yml`, changing only its `uses:` pins
- **THEN** the condition holds, and the workflow file is judged as an Actions file

#### Scenario: Another file under .github
- **WHEN** a Dependabot pull request changes `.github/dependabot.yml`
- **THEN** it isn't queued, because that file is neither a manifest, a lockfile nor an Actions file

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
- **WHEN** troupe#803's CI run, started by its author, was re-run twice by `github-actions[bot]`, and every other
  condition holds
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

### Requirement: On the Dependabot path an Actions file changes only named actions' pins
On the Dependabot path, a changed Actions file SHALL count only when it's modified, not added, removed or renamed, and
it differs from the merge base only in `uses:` lines whose action stays the same, whose new reference is a version
tag or a commit SHA with a version comment, and whose action the metadata names. Any other change to the file SHALL
fail the condition.

#### Scenario: Pins only
- **WHEN** infrastructure#561 changes three `actions/setup-node` pins from `@949feb2… # v7.1.0` to
  `@8fccf15… # v7.2.0` in three workflow files
- **THEN** the files count as Actions changes

#### Scenario: Another line changed too
- **WHEN** a Dependabot pull request also changes a `run:` line, a `with:` input or a trigger in a workflow file
- **THEN** it isn't queued, and the summary names the file and the line

#### Scenario: A different action
- **WHEN** a pin's action changes from `actions/setup-node` to another action
- **THEN** it isn't queued

### Requirement: On the Dependabot path an action's update is judged from its pins
Each action the metadata names SHALL be judged by the versions its changed pins move from and to: the tag, or the
version comment beside a SHA. Every pin of it SHALL move between the same two versions, the new one SHALL be the
version the metadata gives, the kind SHALL agree with the metadata's update type, and only a kind the config allows
SHALL qualify. A pin whose version can't be read SHALL fail the condition.

#### Scenario: An Actions minor update
- **WHEN** `actions/setup-node` goes from v7.1.0 to v7.2.0, and Dependabot calls it `semver-minor`
- **THEN** the condition holds

#### Scenario: An Actions patch update
- **WHEN** `anthropics/claude-code-action` goes from v1.0.290 to v1.0.296, and Dependabot calls it `semver-patch`
- **THEN** the condition holds

#### Scenario: An Actions major update
- **WHEN** `actions/setup-node` goes from v7.2.0 to v8.0.0
- **THEN** it isn't queued, and the summary names the action and the major update

#### Scenario: Pins that disagree
- **WHEN** one pin of an action moves to v7.2.0 and another to v7.1.1
- **THEN** it isn't queued

### Requirement: On the Dependabot path a new SHA pin is the commit its tag names
On the Dependabot path, every new SHA pin SHALL be the commit that its version's tag names in the action's
repository, read from GitHub. A pin that differs, or a tag that can't be read, SHALL fail the condition.

#### Scenario: The tag's commit
- **WHEN** `actions/setup-node@8fccf15…` is commented `# v7.2.0`, and the tag `v7.2.0` names commit `8fccf15…`
- **THEN** the condition holds

#### Scenario: A comment that misstates the pin
- **WHEN** a pin's comment says `# v7.2.0`, but the tag `v7.2.0` names another commit
- **THEN** it isn't queued, and the summary names the pin and the tag's commit

### Requirement: On the Dependabot path a pins-only Actions file isn't protected by a default entry
On the Dependabot path, an Actions file the diff condition proved to change only named actions' pins SHALL NOT count
as protected by the default protected list, such as `.github/**`. An entry of its repository's own protected list,
and a delivered file, SHALL still count. Off the path, nothing changes (owner, 2026-12-16, #588).

#### Scenario: A workflow's Actions update
- **WHEN** a Dependabot patch update changes only `astral-sh/setup-uv` pins in troupe's `.github/workflows/ci.yml`
- **THEN** the workflow doesn't count as protected

#### Scenario: A delivered workflow
- **WHEN** a Dependabot update changes only a pin in troupe's `.github/workflows/guard.yml`, which infrastructure
  delivers
- **THEN** it isn't queued

#### Scenario: A person's pin change
- **WHEN** a person's pull request changes only a `uses:` pin in a workflow
- **THEN** it isn't queued
