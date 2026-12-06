# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: A pull request's run holds no credential without the owner's approval`
- TO: `### Requirement: A pull request's run gets a credential only through main's workflow or the owner's approval`

## MODIFIED Requirements

### Requirement: Every pull request is planned in CI
A pull request into `main` SHALL get a plan made in CI, against the state on `main`, posted on the pull request,
on the route its author and changes call for. The plan is the pull request's evidence. An update SHALL replace the
posted plan, not add to it. A pull request from a fork, or that changes only files OpenTofu never reads, SHALL NOT
be planned, and SHALL NOT ask the owner for an approval.

#### Scenario: A pull request that changes the org shows its plan
- **WHEN** a pull request changes what is declared
- **THEN** a plan showing that change is posted on the pull request, without the owner running anything locally

#### Scenario: A new push replaces the plan
- **WHEN** a pull request that already has a posted plan is pushed to again
- **THEN** the pull request shows one plan: the latest

#### Scenario: A pull request that changes only documentation isn't planned
- **WHEN** a pull request changes only files OpenTofu never reads, such as OpenSpec artifacts or `docs/`
- **THEN** its plan job is skipped, no approval is requested, and the skipped job counts as passed

#### Scenario: A change to a delivered file is planned
- **WHEN** a pull request changes only a file this repository delivers elsewhere, such as `scripts/guard.py`
- **THEN** it is planned like any other, and its plan shows the delivery

### Requirement: A pull request's run gets a credential only through main's workflow or the owner's approval
A pull request's run SHALL get a credential (the App's key, the state passphrase or the DNS host's API token)
without the owner's approval only from `main`'s copy of the pull request plan workflow, in an environment that only
`main` may deploy to. Any other run for a pull request that gets a credential SHALL first wait for the owner's
approval of that run. A run that has no credential SHALL NOT plan, and a pull request's run SHALL NOT reach the
credential for planning `main`.

#### Scenario: A pull request's change to the plan workflow doesn't skip the approval
- **WHEN** a pull request changes the pull request plan workflow, and is planned
- **THEN** the routing follows `main`'s copy of the workflow, and the pull request is routed to the owner's approval

#### Scenario: A branch's own workflow can't take the approval-free credential
- **WHEN** a workflow on any branch but `main` names the member route's environment, on a push or a pull request
- **THEN** GitHub refuses the deployment, and the run gets no secret from it

#### Scenario: The pull request's own workflow, until tofu.yml stops planning pull requests
- **WHEN** `tofu.yml`'s plan job runs the pull request's own copy of `tofu.yml` in `plan-pr`, which any branch may name
- **THEN** it gets the credential only after the owner approves that run

#### Scenario: An unapproved pull request run gets nothing
- **WHEN** a pull request's run needs the owner's approval and the owner hasn't approved it
- **THEN** the run waits, and no step in it has received a secret

#### Scenario: A pull request can't borrow main's plan credential
- **WHEN** a pull request's run asks for the environment that plans `main`
- **THEN** GitHub refuses the deployment

### Requirement: A pull request merges only after its plan succeeds
On this repository, a pull request's plan SHALL be a required check. A pull request that is planned SHALL NOT be
mergeable until its plan has succeeded, after the owner's approval wherever its route needs one. When unsure whether
a file is read by OpenTofu, it SHALL count as read, so a mistake costs a plan rather than a missing one.

#### Scenario: A pull request waits for its plan
- **WHEN** a pull request changes what is declared and its plan hasn't succeeded, because it's running or waits for
  the owner's approval
- **THEN** GitHub refuses to merge it, naming the plan check

#### Scenario: A failed plan blocks the merge
- **WHEN** a pull request's plan fails, for example because the configuration doesn't plan
- **THEN** GitHub refuses to merge it

#### Scenario: A file not known to be ignored is planned
- **WHEN** a pull request changes a file outside the paths known to be ignored by OpenTofu, such as a new top-level
  directory
- **THEN** the pull request is planned

### Requirement: A pull request's plan isn't run again in the merge queue
On this repository, the `plan (pull request)` check SHALL report as skipped on a merge queue's commit, asking for no
approval and holding no credential. The plan of `main` that follows the merge SHALL still be made and approved
before anything applies. A queue's run SHALL NOT wait for, or hold up, a plan or apply of `main`.

#### Scenario: A queued pull request needs no second approval
- **WHEN** a pull request whose plan succeeded joins the merge queue
- **THEN** `plan (pull request)` reports as skipped on the queue's commit without the owner approving anything, and
  the pull request can land once the other required checks pass

#### Scenario: Main is still planned after the queue lands
- **WHEN** the queue lands a pull request that changes what is declared
- **THEN** CI on `main` is followed by `plan (main)`, and nothing applies until the owner approves it

#### Scenario: A queue run while main is being applied
- **WHEN** a pull request joins the queue while an apply of `main` is waiting for approval
- **THEN** the queue's runs proceed without waiting for that apply, and the apply isn't cancelled

### Requirement: A draft pull request isn't tested or planned until it's ready
On a draft pull request, CI's `check` job and every guard-tests leg SHALL be skipped, with `guard tests` reporting
success, and `plan (pull request)` SHALL be skipped without asking the owner for an approval. Marking the pull request
ready for review SHALL run them as any update does. A draft can't merge or join the merge queue, so what it skips
lets nothing land.

#### Scenario: A draft is opened or pushed to
- **WHEN** a draft pull request is opened, or a commit is pushed to one
- **THEN** no guard-tests leg runs, `check` and `plan (pull request)` are skipped, `guard tests` reports success, and
  the owner isn't asked to approve a plan

#### Scenario: A draft is marked ready
- **WHEN** a draft pull request is marked ready for review
- **THEN** CI runs what its changed paths need, and `plan (pull request)` plans when the changed paths need a plan,
  asking the owner's approval only when its route needs one

#### Scenario: A pull request goes back to draft
- **WHEN** a pull request is converted to a draft and then pushed to
- **THEN** that push's run skips the tests and the plan, as for any draft

#### Scenario: The draft check itself fails
- **WHEN** the job that decides what a pull request needs fails on a draft
- **THEN** every leg and the full check run, and the plan asks for approval, as when that job fails on any pull
  request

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

## ADDED Requirements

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
