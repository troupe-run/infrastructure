# Spec Delta

## MODIFIED Requirements

### Requirement: What OpenTofu can't manage is checked whenever main is planned
Whenever CI plans `main` (daily, after CI passes on a merge, or on a manual run), it SHALL also run the drift check
for what OpenTofu can't manage, in a job that doesn't depend on the plan. The job SHALL run only on `main`, and SHALL
read GitHub with a token that can only read, except for the Actions-policy reads, which use the policy token.

#### Scenario: The daily run checks what OpenTofu can't manage
- **WHEN** the daily run of `main`'s plan starts
- **THEN** the drift job runs too, whatever the plan's result

#### Scenario: A failed plan doesn't hide drift
- **WHEN** the plan of `main` fails
- **THEN** the drift job still runs and reports its own result

#### Scenario: A red main doesn't stop the drift job
- **WHEN** a scheduled or manual run's plan fails because CI on `main` failed or is still running
- **THEN** the drift job still runs and reports its own result

#### Scenario: Drift outside OpenTofu doesn't stop the plan
- **WHEN** the drift job finds a difference in the same run as the daily plan
- **THEN** the plan still runs and, if it has changes, still waits for the owner's approval

#### Scenario: A branch can't get the drift job's credential
- **WHEN** a workflow run on any ref other than `main`, a pull request included, asks for the drift job's credential
- **THEN** GitHub refuses the deployment, and the run gets no secret from that environment

#### Scenario: The drift job can't write
- **WHEN** the drift job's read-only token is used for any write to GitHub
- **THEN** GitHub refuses it, because the token holds only read permissions and the workflow token only
  `contents: read`

## ADDED Requirements

### Requirement: The drift job reads the Actions policies with a token of its own
GitHub lets only Administration write read a repository's Actions policies. The drift job SHALL read them with a
second token from the same App, scoped to infrastructure with Administration write and nothing else. Only the policy
reads SHALL use it, and each SHALL be a read. Every other check SHALL keep the read-only token.

#### Scenario: Only the policy reads use the policy token
- **WHEN** the drift job runs its checks
- **THEN** it reads infrastructure's Actions policies with the policy token, and every other check with the read-only
  token

#### Scenario: The policy token is held to reads
- **WHEN** a change makes the drift job send the policy token any call other than a read of the Actions policies,
  give it any permission or repository beyond Administration write on infrastructure, or pass it to any other step
- **THEN** this repository's tests fail, naming what changed

#### Scenario: A CI run without the policy token refuses
- **WHEN** the drift check runs for CI without the policy token, or with it set but empty
- **THEN** it exits before reading anything, naming the missing token, and the drift job fails

#### Scenario: A hand run reads the policies with the owner's login
- **WHEN** the owner runs the drift check by hand without the policy token
- **THEN** it reads the Actions policies, like every other check, with the owner's `gh` login
