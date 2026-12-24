# pr-plan-routes Specification

## Purpose

Which route a pull request's plan takes: the member route that plans without an approval, the owner's approval for
any other, the pull requests that aren't planned at all, and the credential a pull request's run gets only through
main's pull request plan workflow. The plan itself, and the apply on `main`, are `ci-apply`.

## Requirements

### Requirement: A pull request's run gets a credential only through main's pull request plan workflow
A pull request's run SHALL get a credential (the App's key, the state passphrase or the DNS host's API token) only
from `main`'s copy of the pull request plan workflow, in an environment that only `main` may deploy to. A run on the
owner's route SHALL first wait for the owner's approval of that run. A run that has no credential SHALL NOT plan, and
a pull request's run SHALL NOT reach the credential for planning `main`.

#### Scenario: A pull request's change to the plan workflow doesn't skip the approval
- **WHEN** a pull request changes the pull request plan workflow, and is planned
- **THEN** the routing follows `main`'s copy of the workflow, and the pull request is routed to the owner's approval

#### Scenario: A branch's own workflow can't take the approval-free credential
- **WHEN** a workflow on any branch but `main` names the member route's environment, on a push or a pull request
- **THEN** GitHub refuses the deployment, and the run gets no secret from it

#### Scenario: A branch's own workflow can't ask for the owner's approval
- **WHEN** a workflow on any branch but `main` names the owner's route environment, on a push or a pull request
- **THEN** GitHub refuses the deployment, the run gets no secret from it, and the owner isn't asked to approve it

#### Scenario: A pull request gets one plan run
- **WHEN** a ready pull request that changes what OpenTofu reads is opened or pushed to
- **THEN** one `plan (pull request)` run is made for it, by `main`'s pull request plan workflow, and no workflow on the
  pull request's branch plans it

#### Scenario: An unapproved pull request run gets nothing
- **WHEN** a pull request's run needs the owner's approval and the owner hasn't approved it
- **THEN** the run waits, and no step in it has received a secret

#### Scenario: A pull request can't borrow main's plan credential
- **WHEN** a pull request's run asks for the environment that plans `main`
- **THEN** GitHub refuses the deployment

### Requirement: A Python tooling dependency update isn't planned
A pull request that changes only the Python tooling's dependency files at the repository root (`pyproject.toml` and
`uv.lock`), with or without other files OpenTofu never reads, SHALL NOT be planned and SHALL NOT ask the owner for an
approval. This SHALL hold only while no step of the plan or apply runs in the Python project's environment. The
provider lockfile SHALL be planned, since it changes what OpenTofu runs.

#### Scenario: A Python tooling bump isn't planned
- **WHEN** a pull request changes only `uv.lock`, or `uv.lock` and `pyproject.toml`
- **THEN** its plan job is skipped, no approval is requested, and the skipped job counts as passed

#### Scenario: A provider lockfile bump is planned
- **WHEN** a pull request changes `tofu/.terraform.lock.hcl`, alone or with `uv.lock`
- **THEN** it is planned like any other, and needs the owner's approval of its plan run

#### Scenario: Only the root files are skipped
- **WHEN** a pull request changes a `pyproject.toml` or `uv.lock` anywhere but the repository root
- **THEN** it is planned

#### Scenario: A plan step that uses the project's environment
- **WHEN** a step of the `tofu` workflow runs a script in the Python project's environment rather than without it
- **THEN** the repository's tests fail, naming the step, until the step runs without the project or the Python files
  stop being skipped

### Requirement: A Dependabot pull request isn't planned
On this repository, `plan (pull request)` SHALL be skipped on a pull request whose author is `dependabot[bot]`, without
asking the owner for an approval, and the skipped job SHALL count as passed. The author SHALL be read from the pull
request, never from whoever started or re-ran the run. Every other pull request SHALL be planned as before.

#### Scenario: Dependabot opens or updates a pull request
- **WHEN** Dependabot opens a pull request, or rebases one, whatever paths it changes
- **THEN** `plan (pull request)` is skipped with a notice saying why, the owner isn't asked to approve a plan, and the
  check counts as passed

#### Scenario: Someone re-runs a Dependabot pull request's workflow
- **WHEN** a person re-runs the pull request plan workflow on a Dependabot pull request
- **THEN** the plan is still skipped, as it was for Dependabot's run

#### Scenario: A person's pull request
- **WHEN** a pull request whose author isn't `dependabot[bot]` changes what OpenTofu reads
- **THEN** it is planned, on the route its author and changes call for

#### Scenario: Main is still planned after a Dependabot update lands
- **WHEN** a Dependabot pull request that changes what OpenTofu reads merges
- **THEN** `plan (main)` plans it with the secrets, and nothing applies until the owner approves it

#### Scenario: The check itself fails
- **WHEN** the job that decides what a pull request needs fails on a Dependabot pull request
- **THEN** the plan asks for approval, as when that job fails on any pull request

### Requirement: An org member's pull request plans without an approval
A ready pull request SHALL plan without the owner's approval when its author's association is `OWNER` or `MEMBER`,
its head is a branch of this repository, and, of what OpenTofu reads, it changes only data files under `tofu/`
(`*.json` or `*.yml`, not OpenTofu's JSON configuration or variable files) and leaves no symlink. The association
and head SHALL be read from the pull request's event, never from whoever started or re-ran the run. The run's
summary SHALL say which route it took and why.

#### Scenario: The owner's agent opens a pull request that changes data
- **WHEN** a pull request from a branch of this repository, by a member, changes only `tofu/labels/troupe.json` and
  `docs/`, and is marked ready
- **THEN** its plan is posted without the owner approving anything, and the summary says it took the member route

#### Scenario: A pull request after the owner's membership is hidden
- **WHEN** a pull request's author association reads anything but `OWNER` or `MEMBER`, such as `CONTRIBUTOR`
- **THEN** its plan waits for the owner's approval, and the summary says the author isn't a member

#### Scenario: A pull request from a fork
- **WHEN** a pull request's head is in another repository, whoever its author is
- **THEN** it isn't planned, its plan check is skipped and counts as passed, and the summary says forks aren't
  planned

### Requirement: A pull request that changes code waits for the owner
A pull request SHALL plan only after the owner's approval when it changes anything OpenTofu reads other than a data
file under `tofu/`, such as any `.tf` file, `.github/**`, `scripts/**`, the provider lock or `org-profile/`, or when it
leaves a symlink anywhere. Any OpenTofu code can read the process environment, so no rule over the code's text decides
this. The summary SHALL name each reason.

#### Scenario: A change to the declaration
- **WHEN** a member's pull request changes `tofu/repositories.tf`
- **THEN** its plan waits for the owner's approval, and the summary names `tofu/repositories.tf`

#### Scenario: A change to a script the plan runs
- **WHEN** a member's pull request changes `scripts/tofu.py`
- **THEN** its plan waits for the owner's approval, and the summary names `scripts/tofu.py`

#### Scenario: A data file that is a symlink
- **WHEN** a member's pull request adds `tofu/labels/x.json` as a symlink
- **THEN** its plan waits for the owner's approval, and the summary says the file is a symlink

### Requirement: A pull request that can't be routed waits for the owner
When the routing can't decide, because the job that routes fails, or the pull request's merge commit or changed
paths can't be read, the plan SHALL use the owner's approval route, never the member route. A pull request with no
merge commit, such as one with conflicts, SHALL fail its routing with a message saying so.

#### Scenario: The routing job fails
- **WHEN** the job that decides a pull request's route fails
- **THEN** the plan runs in the environment the owner approves, and waits for that approval

#### Scenario: A pull request with conflicts
- **WHEN** a ready pull request conflicts with `main`, so GitHub makes no merge commit for it
- **THEN** the routing job fails with a message saying to resolve the conflicts, and the plan waits for the owner's
  approval, as for any routing that fails

### Requirement: The member route loads only providers locked on main
On the member route, the plan SHALL initialise with the provider lock read-only, so that it loads only the providers,
at the versions and checksums, that the lock on `main` names. A configuration that needs any other provider SHALL fail
to initialise, before any credential reaches a provider.

#### Scenario: A provider the lock doesn't name
- **WHEN** the member route plans a configuration that needs a provider the lock on `main` doesn't name
- **THEN** the plan fails at initialisation, naming the provider, and plans nothing
