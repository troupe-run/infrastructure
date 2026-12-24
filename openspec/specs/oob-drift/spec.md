# oob-drift Specification

## Purpose

The drift job: what OpenTofu can't manage, checked whenever `main` is planned, what the job fails on and says it
checked, and the token it reads the Actions policies with. When `main` is planned is `ci-apply`.

## Requirements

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

### Requirement: The drift job fails on a difference or an unreadable check, and says what it checked
The drift job SHALL run every check the drift check has, the same checks as a hand run. It SHALL fail when the check
finds a difference, and SHALL put each difference in the run's summary and annotations. A check that can't be read
SHALL fail the job, naming the check, and SHALL never count as "no difference". The run's summary SHALL list the
checks it ran.

#### Scenario: A difference fails the daily run
- **WHEN** the daily run finds that something in `oob/` differs from GitHub, such as a repository's dependency graph
  turned off by hand
- **THEN** the drift job fails, and its summary and an error annotation name the difference

#### Scenario: Nothing differs
- **WHEN** every check matches its declaration
- **THEN** the drift job succeeds, and its summary lists the checks that ran

#### Scenario: A check that can't be read fails the run
- **WHEN** one check's read fails, for example with a 403 or a network error
- **THEN** the drift job still runs every other check, then fails, naming the check that couldn't be read

#### Scenario: CI leaves no check out
- **WHEN** the drift job runs
- **THEN** it reads everything a hand run of the drift check reads, the org's App installations included

### Requirement: The event policy that allows the pull request plan is checked for drift
The repository Actions event policy that allows `pull_request_target` SHALL allow it for the pull request plan
workflow only, and SHALL be declared in the drift check. The drift job SHALL fail when the policy is missing, allows
the event for any other workflow, or allows another event, and when it can't be read.

#### Scenario: The policy is widened by hand
- **WHEN** someone changes the policy on GitHub to allow `pull_request_target` for every workflow
- **THEN** the next drift job fails, naming the policy and the difference

#### Scenario: The policy is deleted
- **WHEN** the policy is deleted on GitHub
- **THEN** the next drift job fails, saying the declared policy is missing, and pull request plans fail to start
  until it's restored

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
