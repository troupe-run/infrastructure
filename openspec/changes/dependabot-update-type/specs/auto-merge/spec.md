## MODIFIED Requirements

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

## ADDED Requirements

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
