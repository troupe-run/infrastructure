## ADDED Requirements

### Requirement: A Dependabot pull request isn't planned
On this repository, `plan (pull request)` SHALL be skipped on a pull request whose author is `dependabot[bot]`, without
asking the owner for an approval, and the skipped job SHALL count as passed. The author SHALL be read from the pull
request, never from whoever started or re-ran the run. Every other pull request SHALL be planned as before.

#### Scenario: Dependabot opens or updates a pull request
- **WHEN** Dependabot opens a pull request, or rebases one, whatever paths it changes
- **THEN** `plan (pull request)` is skipped with a notice saying why, the owner isn't asked to approve a plan, and the
  check counts as passed

#### Scenario: Someone re-runs a Dependabot pull request's workflow
- **WHEN** a person re-runs the `tofu` workflow on a Dependabot pull request
- **THEN** the plan is still skipped, as it was for Dependabot's run

#### Scenario: A person's pull request
- **WHEN** a pull request whose author isn't `dependabot[bot]` changes what OpenTofu reads
- **THEN** it is planned, and waits for the owner's approval of its plan run

#### Scenario: Main is still planned after a Dependabot update lands
- **WHEN** a Dependabot pull request that changes what OpenTofu reads merges
- **THEN** `plan (main)` plans it with the secrets, and nothing applies until the owner approves it

#### Scenario: The check itself fails
- **WHEN** the job that decides what a pull request needs fails on a Dependabot pull request
- **THEN** the plan asks for approval, as when that job fails on any pull request
