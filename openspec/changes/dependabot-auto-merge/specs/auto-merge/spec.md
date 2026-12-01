## ADDED Requirements

### Requirement: A Dependabot pull request is judged on the Dependabot path
The evaluator SHALL judge a pull request on the Dependabot path when, and only when, GitHub's API reports its author as
Dependabot's account: a bot with Dependabot's account id. Its title, branch name and body SHALL NOT decide the path.
On that path, every condition of the rule SHALL apply except the ones this spec says the path replaces.

#### Scenario: A Dependabot pull request
- **WHEN** troupe-run/troupe#579, opened by `dependabot[bot]`, is judged
- **THEN** it's judged on the Dependabot path, and the run's record says so

#### Scenario: A person's pull request that looks like Dependabot's
- **WHEN** a person opens a pull request titled "chore(deps): Bump ruff from 0.17.5 to 0.17.6" on a branch named
  `dependabot/uv/ruff-0.17.6`
- **THEN** it's judged on the usual path, as a person's pull request

#### Scenario: Another bot's pull request
- **WHEN** a release pull request opened by `troupe-run-release[bot]` is judged
- **THEN** it isn't judged on the Dependabot path, and isn't queued, because its commits are a bot's

### Requirement: On the Dependabot path every commit is Dependabot's and GitHub-signed
On the Dependabot path, a pull request SHALL qualify only when every commit it adds is authored by Dependabot's
account, committed by GitHub, verified by GitHub as signed, and carries a `Signed-off-by:` trailer. This replaces "every
commit is a person's" on that path only. A commit whose author, committer or verification can't be read SHALL fail
the condition.

#### Scenario: Dependabot's own commit
- **WHEN** the only commit is authored by `dependabot[bot]`, committed by GitHub, verified and signed off
- **THEN** the condition holds

#### Scenario: A person's commit on Dependabot's branch
- **WHEN** the owner pushes a commit of their own onto a Dependabot pull request's branch
- **THEN** it isn't queued

#### Scenario: An unverified commit
- **WHEN** a commit claims Dependabot as its author but GitHub doesn't verify its signature
- **THEN** it isn't queued

### Requirement: On the Dependabot path the head's runs were started by Dependabot
On the Dependabot path, a pull request SHALL qualify only when every workflow run GitHub started for its head from a
pull request event was started by an account the config lists for Dependabot's pull requests, as both its actor and
its triggering actor. This replaces "the head was pushed by the author" on that path only. A head with no such run, or
runs that can't be listed, SHALL fail the condition.

#### Scenario: Dependabot and the issue-linking App
- **WHEN** the head's runs were started by `dependabot[bot]` and `troupe-run-dependabot[bot]`
- **THEN** the condition holds

#### Scenario: Someone else started a run
- **WHEN** one of the head's runs was started by the owner
- **THEN** it isn't queued

### Requirement: On the Dependabot path only a minor or patch update qualifies
On the Dependabot path, a pull request SHALL qualify only when every dependency its commits' Dependabot metadata names
is updated by a minor or patch version, judged from the version numbers and agreeing with Dependabot's own update
type. A major update, missing or unreadable metadata, or versions that can't be compared SHALL fail the condition.

#### Scenario: A patch update
- **WHEN** pydantic goes from 2.14.3 to 2.14.4, and Dependabot calls it `semver-patch`
- **THEN** the condition holds

#### Scenario: A major update
- **WHEN** typescript goes from 6.0.3 to 7.0.2
- **THEN** it isn't queued, and the summary names typescript and the major update

#### Scenario: Metadata that disagrees with the versions
- **WHEN** Dependabot calls an update `semver-patch` but its versions differ in the minor number
- **THEN** it isn't queued

#### Scenario: No metadata
- **WHEN** a Dependabot commit has no `updated-dependencies` block
- **THEN** it isn't queued, and the summary says the update can't be read

### Requirement: A 0.y version's minor number counts as minor
When the version a dependency is updated from starts with 0, a change in its second number SHALL count as a minor
update, and a change only after that as a patch update. A change from 0 to 1 or more in its first number SHALL count
as a major update (owner, 2026-12-01).

#### Scenario: A 0.y minor update
- **WHEN** `@astrojs/starlight` goes from 0.42.11 to 0.43.1
- **THEN** it counts as a minor update, and qualifies under every other condition

#### Scenario: Leaving 0
- **WHEN** a dependency goes from 0.9.3 to 1.0.0
- **THEN** it counts as a major update, and isn't queued

### Requirement: On the Dependabot path only dependency versions change
On the Dependabot path, a pull request SHALL qualify only when every file it changes is a dependency manifest or a
lockfile the config lists, and each manifest's only change, read by parsing both its versions, is the version
specifier of a dependency the metadata names. Any other change to a manifest SHALL fail the condition.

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
- **WHEN** Dependabot updates `astral-sh/setup-uv` in `.github/workflows/ci.yml`
- **THEN** it isn't queued, because a workflow is neither a manifest nor a lockfile, and is protected

### Requirement: On the Dependabot path the diff check replaces Claude's review
On the Dependabot path, the review condition SHALL NOT apply: Claude's review skips bots' pull requests, and the
path's commit, update and diff conditions, with every required check green, stand in for it (owner, 2026-12-01).

#### Scenario: No review on a Dependabot pull request
- **WHEN** a Dependabot patch update's review result says coverage `unknown`, and every other condition holds
- **THEN** it's queued

## MODIFIED Requirements

### Requirement: Claude's review read everything
A pull request off the Dependabot path SHALL qualify only when the review of its head completed with coverage
`complete`. When every commit after the last commit whose review completed with coverage `complete` changes only files
under `openspec/`, that review SHALL count for the head.

#### Scenario: Coverage at the floor only
- **WHEN** the head's review completed, read every source and test file, and left prose unread (`incomplete`)
- **THEN** it isn't queued

#### Scenario: An archive-only push
- **WHEN** the review of commit A was complete, and the only commit since moves `openspec/changes/auto-merge/` into
  `openspec/changes/archive/`
- **THEN** A's review counts, and the condition holds

#### Scenario: A code push after the complete review
- **WHEN** a commit after the complete review changes `scripts/auto_merge.py`
- **THEN** the earlier review doesn't count, and the head's own review decides

#### Scenario: No review result
- **WHEN** the head's review result can't be found or read
- **THEN** it isn't queued, and the run's summary says the result couldn't be read

### Requirement: Every commit is a person's and the head was pushed by the author
A pull request off the Dependabot path SHALL qualify only when no commit it adds is authored or committed by a bot
account, and every workflow run GitHub started for its head from a pull request event was started by the pull
request's author. A commit or a run whose author, committer or actor can't be read, or a head with no such run, SHALL
fail the condition.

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

### Requirement: Nothing protected changes
A pull request SHALL qualify only when no changed path matches its repository's protected list and it deletes no
component. Deleting any `pyproject.toml`, any `package.json`, or any `openspec/specs/*/spec.md` SHALL count as
deleting a component. Every path in the repository's `.github/guard-delivery.json` SHALL be protected. On the
Dependabot path, a manifest whose only change is dependency version specifiers SHALL NOT count as protected.

#### Scenario: A workflow
- **WHEN** a website pull request changes `.github/workflows/deploy.yml`
- **THEN** it isn't queued

#### Scenario: Masking code
- **WHEN** a troupe pull request changes `packages/troupe/src/troupe/core/masking.py`
- **THEN** it isn't queued

#### Scenario: A deleted plugin
- **WHEN** a troupe pull request deletes `plugins/runner-foo/pyproject.toml` with the rest of that plugin
- **THEN** it isn't queued

#### Scenario: The rule's own files
- **WHEN** an infrastructure pull request changes `auto-merge.toml`, `scripts/auto_merge.py` or `oob/`
- **THEN** it isn't queued

#### Scenario: A person's change to a root manifest
- **WHEN** a person's pull request changes only a dependency's version in the root `package.json`
- **THEN** it isn't queued

#### Scenario: Dependabot's version change to a root manifest
- **WHEN** a Dependabot minor update changes only `vitest`'s version range in website's root `package.json`
- **THEN** the root manifest doesn't count as protected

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
  `package.json` with the lockfiles `uv.lock` and `package-lock.json`

#### Scenario: An unknown update type
- **WHEN** the config's Dependabot update types list `breaking`
- **THEN** the run fails, naming the key and the valid types, and queues nothing
