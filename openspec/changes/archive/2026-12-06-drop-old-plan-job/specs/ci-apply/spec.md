# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: A pull request's run gets a credential only through main's workflow or the owner's approval`
- TO: `### Requirement: A pull request's run gets a credential only through main's pull request plan workflow`

## MODIFIED Requirements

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
