# auto-merge-dependabot Specification

## Purpose

The safe-PR rule's Dependabot path: which of Dependabot's pull requests qualify for auto-merge without the owner, from
its signed commits, the runs it started, the kind of update its versions or an action's pins show, and a diff that
changes only dependency versions. The rest of the rule, and what the evaluator does with a verdict, is `auto-merge`.

## Requirements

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
account, committed by GitHub, and verified by GitHub as signed, and, where its repository's `main` rules require
`DCO`, carries a `Signed-off-by:` trailer. This replaces "every commit is a person's" on that path only. A commit whose
author, committer or verification can't be read SHALL fail the condition.

#### Scenario: Dependabot's own commit
- **WHEN** the only commit is authored by `dependabot[bot]`, committed by GitHub, verified and signed off
- **THEN** the condition holds

#### Scenario: Dependabot's commit without sign-off in website
- **WHEN** a website Dependabot pull request's only commit is Dependabot's, committed by GitHub and verified, but has
  no `Signed-off-by:` trailer
- **THEN** the condition holds

#### Scenario: Dependabot's commit without sign-off in troupe
- **WHEN** a troupe Dependabot pull request's only commit is Dependabot's, committed by GitHub and verified, but has
  no `Signed-off-by:` trailer
- **THEN** it isn't queued

#### Scenario: A person's commit on Dependabot's branch
- **WHEN** the owner pushes a commit of their own onto a Dependabot pull request's branch
- **THEN** it isn't queued

#### Scenario: An unverified commit
- **WHEN** a commit claims Dependabot as its author but GitHub doesn't verify its signature
- **THEN** it isn't queued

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

### Requirement: On the Dependabot path only a minor or patch update qualifies
On the Dependabot path, a pull request SHALL qualify only when every dependency its commits' Dependabot metadata names
is updated by a minor or patch version, judged from the version numbers and agreeing with Dependabot's own update
type when it gives one. A major update, missing or unreadable metadata, or versions that can't be compared SHALL fail
the condition.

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

### Requirement: On the Dependabot path the diff check replaces Claude's review
On the Dependabot path, the review condition SHALL NOT apply: Claude's review skips bots' pull requests, and the
path's commit, update and diff conditions, with every required check green, stand in for it (owner, 2026-12-01).

#### Scenario: No review on a Dependabot pull request
- **WHEN** a Dependabot patch update's review result says coverage `unknown`, and every other condition holds
- **THEN** it's queued

### Requirement: On the Dependabot path a version-only manifest isn't protected by a manifest entry
On the Dependabot path, a manifest the diff condition proved to change only named dependencies' version specifiers
SHALL NOT count as protected by a protected entry that is itself a manifest name, such as the root `pyproject.toml`.
Any other protected entry that matches it, and a delivered file, SHALL still count. Off the path, nothing changes.

#### Scenario: Dependabot's version change to a root manifest
- **WHEN** a Dependabot minor update changes only `vitest`'s version range in website's root `package.json`
- **THEN** the root manifest doesn't count as protected

#### Scenario: A version-only manifest under another protected entry
- **WHEN** a Dependabot patch update changes only a version in infrastructure's `scripts/tool/pyproject.toml`
- **THEN** it isn't queued, because `scripts/**` still protects it

#### Scenario: A person's change to a root manifest
- **WHEN** a person's pull request changes only a dependency's version in the root `package.json`
- **THEN** it isn't queued

### Requirement: An update Dependabot gives no update type for is judged from its versions
When Dependabot's metadata names a dependency with no `update-type`, as it does for requirement ranges and indirect
dependencies, the kind SHALL be the largest move among the changed lockfiles' versions of it and the bounds of its
changed manifest specifiers, paired by operator. Dependabot's version SHALL be the lockfile's new version, or with no
lockfile move a bound of every changed specifier. An `update-type` that is present but isn't a semver update type
SHALL still fail the condition.

#### Scenario: An indirect patch update
- **WHEN** website#185 moves fast-xml-parser from 5.12.0 to 5.12.1 in `package-lock.json` only, and its metadata says
  `dependency-type: indirect` with no update type
- **THEN** it counts as a patch update, and the condition holds

#### Scenario: A requirement-range patch update
- **WHEN** troupe#619 changes uv-build's requirement from `>=0.13.8,<0.14` to `>=0.13.10,<0.14`, with no lockfile
  change, and its metadata names version 0.13.10 with no update type
- **THEN** it counts as a patch update, and the condition holds

#### Scenario: A range that widens to a new major
- **WHEN** a requirement with no update type moves from `>=1.2,<2` to `>=1.2,<3`
- **THEN** it counts as a major update, and isn't queued

#### Scenario: Versions that disagree
- **WHEN** Dependabot names version 3.59.0 with no update type, and the lockfile moves the dependency to 3.60.0
- **THEN** it isn't queued, and the summary names both versions

#### Scenario: Nothing to read the kind from
- **WHEN** Dependabot gives no update type, and no changed lockfile or manifest moves the dependency
- **THEN** it isn't queued, and the summary says the update can't be read

#### Scenario: An update type that isn't one
- **WHEN** a dependency's `update-type` is `security`
- **THEN** it isn't queued, and the summary says the update can't be read

### Requirement: A pyproject's build requirements are a dependency list
On the Dependabot path, a `pyproject.toml`'s `[build-system] requires` SHALL be read as a dependency list, like
`[project] dependencies`: a change to it passes the manifest check only when it changes the version specifier of a
dependency the metadata names.

#### Scenario: A build backend's requirement
- **WHEN** troupe#619 changes `uv_build>=0.13.8,<0.14` to `uv_build>=0.13.10,<0.14` in fifteen packages'
  `[build-system] requires`, and Dependabot names uv-build
- **THEN** the manifest check holds for each of them

#### Scenario: A build backend changed
- **WHEN** a Dependabot pull request also changes a `pyproject.toml`'s `build-backend`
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
