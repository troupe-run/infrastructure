# ci-apply Specification

## Purpose

How a declared change reaches the org from CI: the plan on every pull request, and the plan, approval and apply on
`main`. Covers the environments that gate them, and the commit of the new state after an apply.

## Requirements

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

### Requirement: Main is applied only after the owner approves its plan
After every push to `main`, CI SHALL plan and show the plan before asking for approval. It SHALL then wait for the
owner's approval, and apply exactly the saved plan the owner saw. A plan with no changes SHALL end the run without
asking for approval. Only the owner SHALL be able to approve. Rejecting it, or not approving it, SHALL leave the org
unchanged.

#### Scenario: An approved plan is applied
- **WHEN** a merge to `main` changes what is declared and the owner approves the plan shown in the run
- **THEN** that saved plan, and nothing else, is applied

#### Scenario: A rejected plan changes nothing
- **WHEN** the owner rejects the approval
- **THEN** nothing is applied, and the change stays pending until a later run is approved

#### Scenario: Nothing to apply asks nothing
- **WHEN** a push to `main` leaves the declaration and the org in agreement
- **THEN** the run ends after the plan, with no approval requested

### Requirement: Only main can apply
An apply SHALL run only on `main`, after the owner's approval. The credential that can change the org SHALL reach a
workflow run only when the run is on `main` or the owner has approved it. A run on any other branch SHALL NOT reach
the environments that `main` uses.

#### Scenario: A branch can't apply
- **WHEN** a workflow run on a branch other than `main` asks for the apply environment
- **THEN** GitHub refuses the deployment, and the run gets no secret from that environment

#### Scenario: Removing or weakening main's environments fails the check
- **WHEN** a change deletes the declaration of the environment that plans `main` or the apply environment, lets
  either deploy from a branch other than `main`, lets admins bypass either, or removes the owner as the apply
  environment's required reviewer
- **THEN** `scripts/check.py` fails, naming the environment and what changed, before any plan is made

### Requirement: Applies don't overlap
At most one of CI's plan-and-apply runs on `main` SHALL be in progress at a time. A later run SHALL wait for the
earlier one to finish. An apply SHALL refuse a saved plan whose state has changed since the plan was made.

#### Scenario: Two merges in a row
- **WHEN** a second merge lands while the first run is waiting for approval
- **THEN** the second run starts after the first has finished, and plans against the state the first left

### Requirement: A plan of main reads main's current state
Every plan of `main` SHALL be made with the state on `main` when the plan starts, never an older one. A run after CI on
a merge SHALL plan the newest commit with that merge's declaration and `main`'s current state: the merge, or an App
state commit straight after it. If none has, because state was committed after a later merge, it SHALL plan nothing,
say why in its summary, and ask for no approval.

#### Scenario: A merge another run already applied asks nothing
- **WHEN** a scheduled or manual run applies a merge before CI on that merge has finished, and the merge's own run
  then starts
- **THEN** that run plans `main`'s head with the state the apply left, shows no changes, and asks for no approval

#### Scenario: Two merges in a row
- **WHEN** a second merge's run waits behind the first's approval, and the first's apply commits new state
- **THEN** the second run plans with that new state, and its plan shows only what the second merge changes

#### Scenario: An apply before a later merge doesn't hold the earlier merge up
- **WHEN** a merge's run starts after an apply has committed state and then a later merge has landed, with no state
  committed since
- **THEN** the run plans the merge's declaration with that state, whatever the later merge's CI concludes

#### Scenario: State committed after a later merge
- **WHEN** a merge's run starts after a later merge has landed and an apply has then committed state
- **THEN** the run plans nothing and asks for no approval, and its summary names the later merge whose run plans
  with the current state

#### Scenario: A merge with the current state is planned as itself
- **WHEN** a merge's run starts and the merge's state file is the one on `main`'s head, whether or not later merges
  have landed
- **THEN** the run plans that merge, as before this requirement

#### Scenario: A scheduled run that waited plans main's head
- **WHEN** a scheduled or manual run waits behind another run's apply, and the apply commits new state
- **THEN** it plans `main`'s head as it is when its plan starts, not the commit it was started on

#### Scenario: The summary names what was planned
- **WHEN** a run on `main` plans a commit other than the one it was started for
- **THEN** its summary names both commits and why the other was planned

#### Scenario: A commit that isn't on main fails the run
- **WHEN** a run after CI is for a commit that `main`'s history doesn't contain
- **THEN** the plan job fails, naming the commit, and nothing is planned or offered for approval

### Requirement: The new state reaches main after every apply
After an apply, whether it succeeded or failed part way, CI SHALL commit the resulting encrypted state to `main` as
the infrastructure App, in one Conventional Commit that names the commit that was applied, whatever the state's
size. That commit SHALL NOT start another plan. If the commit can't be made, the run SHALL fail, and keep the
encrypted state where the owner can recover it.

#### Scenario: State follows an apply
- **WHEN** an approved apply finishes
- **THEN** `main` has a new commit by the App that changes only `tofu/terraform.tfstate`, and no plan-and-apply run
  starts for it

#### Scenario: A large state is committed
- **WHEN** an approved apply finishes and the state is larger than an operating system allows in one command-line
  argument (128 KB on Linux)
- **THEN** the state is committed to `main` like any other

#### Scenario: A failed state commit isn't lost
- **WHEN** an apply succeeds but committing the state fails
- **THEN** the run fails, and the encrypted state is kept as an artifact of the run

### Requirement: CI runs can be started by hand on main
The owner SHALL be able to start a plan-and-apply run on `main` by hand, for example after drift or a rejected
approval. It follows the same plan, approval and apply.

#### Scenario: Drift is planned on demand
- **WHEN** the owner starts the run by hand after a change was made on GitHub outside OpenTofu
- **THEN** the run plans the drift's reversal and waits for approval like any other

### Requirement: Main is planned every day
CI SHALL plan `main` once a day, whether or not anything merged. The plan SHALL be shown, and a plan with changes
SHALL wait for the owner's approval and apply as any plan of `main` does. A plan with no changes SHALL end the run
without asking for approval. The daily plan SHALL run whatever commit `main`'s head is, the App's state commit
included.

#### Scenario: Drift shows within a day
- **WHEN** a managed file or setting is changed on GitHub outside a delivery or an apply, and nothing merges
  afterwards
- **THEN** within a day, a run on `main` shows a plan restoring it and waits for the owner's approval

#### Scenario: The state commit is planned too
- **WHEN** the daily plan runs and `main`'s head is the App's state commit after an apply
- **THEN** the run plans `main` rather than skipping

#### Scenario: No drift asks nothing
- **WHEN** the daily plan finds the declaration and the org in agreement
- **THEN** the run ends after the plan, with no approval requested

### Requirement: A scheduled or manual plan of main waits for green CI
Before a scheduled or manual run plans `main`, it SHALL check CI on the commit CI runs on for `main`'s head: the newest
commit on `main` that changes more than `tofu/terraform.tfstate`, or one after it that CI ran on. It SHALL plan only
once that CI has passed, waiting while CI is pending or running, up to a time limit. No input SHALL let a run skip
this check. A run after CI on a merge SHALL be unchanged.

#### Scenario: Green CI is planned as before
- **WHEN** a scheduled or manual run starts and CI passed on `main`'s newest commit that CI runs on
- **THEN** the run plans `main`'s head, as it did before this requirement

#### Scenario: The App's state commit is looked past
- **WHEN** a scheduled run starts and `main`'s head is the App's state commit after an apply
- **THEN** the run checks CI on the commit before it, the one that was applied, and plans `main`'s head once that
  CI has passed

#### Scenario: Running CI is waited for
- **WHEN** a scheduled or manual run starts while CI on that commit is queued or running
- **THEN** the run waits, and plans once CI passes, or fails as for red CI if CI fails

#### Scenario: A manual run can't skip the check
- **WHEN** the owner starts the run by hand while CI on `main` is red
- **THEN** it fails as a scheduled run does, and the run takes no input that skips the check

#### Scenario: A run after CI on a merge is unchanged
- **WHEN** CI passes on a merge to `main` and its run starts
- **THEN** that run plans as before this requirement, without checking CI again

### Requirement: A red main fails a scheduled or manual plan, saying how to recover
When CI on that commit concluded anything but success, or didn't finish within the time limit, a scheduled or manual
run SHALL fail before planning or asking for approval, unless a newer merge superseded it. Its summary SHALL name the
commit, link the CI run, and say how to recover: a fix pull request, a re-run of the failed CI job, or a break-glass
apply from the owner's machine.

#### Scenario: Red CI fails the run before planning
- **WHEN** a scheduled or manual run starts and CI failed on `main`'s newest commit that CI runs on
- **THEN** the plan job fails without planning or asking for approval, and its summary names the commit, links the
  failed CI run, and lists the three ways to recover

#### Scenario: A cancelled CI run isn't green
- **WHEN** CI on that commit was cancelled and `main` on GitHub hasn't moved past it with a commit CI runs on, or CI
  timed out or concluded anything else but success
- **THEN** the run fails as for red CI

#### Scenario: CI that doesn't finish in time fails the run
- **WHEN** CI on that commit hasn't finished within the time limit
- **THEN** the plan job fails without planning, saying CI didn't finish and naming the commit

#### Scenario: A red main fails every daily run until it's green
- **WHEN** CI on `main` stays red across several days
- **THEN** each daily run fails the same way, and the first daily run after CI passes plans as usual

### Requirement: A scheduled or manual plan superseded by a newer merge plans nothing
When CI on the commit a scheduled or manual run checked was cancelled, the run SHALL check whether `main` on GitHub
has since moved past that commit with a commit CI runs on. If it has, the run SHALL plan nothing, ask for no approval
and not fail. Its summary SHALL name the commit checked and the newest commit since that CI runs on, whose own run
plans it. A check that can't be read, or answers anything else, SHALL fail the run as for red CI.

#### Scenario: A merge during the wait cancels the CI it waited for
- **WHEN** a manual run is waiting for CI on `main`'s head, and a newer merge lands and CI's concurrency cancels that
  CI run
- **THEN** the run doesn't plan, ask for approval or fail, its summary names both commits and says the newer one's run
  plans it, and the drift job still runs

#### Scenario: The App's state commit has landed on top of the newer merge
- **WHEN** a run's CI was cancelled, and since then a merge and then the App's state commit after its apply have landed
- **THEN** the run is superseded, and its summary names the merge, not the state commit, as the one whose run plans
  `main`

#### Scenario: A cancel with main unmoved still fails
- **WHEN** CI on the commit checked was cancelled and `main` on GitHub is still at that commit
- **THEN** the run fails as for red CI

#### Scenario: Only state commits since the cancel
- **WHEN** CI on the commit checked was cancelled and the only commits on `main` since change nothing but
  `tofu/terraform.tfstate`
- **THEN** the run fails as for red CI, since no newer CI run will plan it

#### Scenario: The check of main can't be read
- **WHEN** CI on the commit checked was cancelled and GitHub can't be asked whether `main` has moved, or answers that
  the two have diverged or with anything else this doesn't know
- **THEN** the run fails, naming what it couldn't read, and plans nothing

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

### Requirement: CI tests each version of the code once
This repository's tests (the `check` and `guard tests` jobs) SHALL run once for each update to a ready pull request,
merged onto `main`, and in full on each commit a merge queue tests. A push to `main` that changes more than the state
file SHALL run them in full unless the queue passed that commit. A push to another branch, and the App's state
commit, SHALL NOT run them. The `guard` check's triggers are set by "The rules are re-checked on GitHub"
(development-workflow).

#### Scenario: A pull request is tested once
- **WHEN** a commit is pushed to a branch that has an open pull request into `main` that isn't a draft
- **THEN** each of the `check` and `guard tests` checks reports once on that commit, from the pull request's run

#### Scenario: A merge to main is tested, and then planned
- **WHEN** a commit reaches `main` without the merge queue having passed it
- **THEN** CI runs the full check and every guard-tests leg on `main`'s new head, whatever paths the commit changed,
  and the plan of `main` follows that run once it passes

#### Scenario: The state commit isn't tested again
- **WHEN** the App commits the state to `main` after an apply, changing only the state file
- **THEN** CI doesn't run its tests on that commit, and the `guard` check still runs on the push

#### Scenario: A branch with no pull request
- **WHEN** a branch other than `main` is pushed and no pull request is open for it
- **THEN** CI doesn't run its tests, and the `guard` check still runs on the push

### Requirement: A change runs the checks its paths need
This repository SHALL declare a scope, in its check-paths declaration, for each of its declarations that only some
tests read: DNS records, milestones, labels, the OpenTofu configuration, the docs and the out-of-band declarations
(`oob/`). A commit, and a pull request's `check` job, SHALL run what the guard's check-scope answer gives for the
changed paths: nothing, those scopes, or the full check. Every non-test gate runs in a scoped check.

#### Scenario: A DNS-only pull request
- **WHEN** a pull request changes only `tofu/dns.json` and files under `openspec/`
- **THEN** its `check` job runs `scripts/check.py --scope dns`: ruff, mypy, `tofu fmt`, `tofu validate` and `tflint`, and
  only the tests tagged `dns`, and the job reports success when they pass

#### Scenario: A DNS-only commit
- **WHEN** a commit stages only `tofu/dns.json` and its change's `tasks.md`
- **THEN** the pre-commit check runs `scripts/check.py --scope dns`, and the guard says so

#### Scenario: An oob-only commit
- **WHEN** a commit stages only files under `oob/`, with or without files under `openspec/`
- **THEN** the pre-commit check runs `scripts/check.py --scope oob`, and only the tests tagged `oob` run

#### Scenario: Two declarations change
- **WHEN** a pull request changes `tofu/milestones.json` and a file under `tofu/labels/`
- **THEN** its `check` job runs `scripts/check.py --scope labels --scope milestones`

#### Scenario: Only skipped paths change
- **WHEN** a pull request changes only files under `openspec/`
- **THEN** its `check` job runs no gate and reports success

#### Scenario: Any other path changes
- **WHEN** a pull request changes a path in no scope and not skipped, such as `scripts/tofu.py`, a new top-level file
  or `scripts/check-paths.toml` itself
- **THEN** its `check` job runs the full check

#### Scenario: The changed paths can't be listed
- **WHEN** the `check` job can't list the pull request's changed paths, or the list is empty
- **THEN** it runs the full check

#### Scenario: A malformed declaration in a pull request
- **WHEN** a pull request's `scripts/check-paths.toml` is malformed
- **THEN** its `check` job fails, naming the file, what's wrong and the fix

#### Scenario: Every test that reads a changed declaration is selected
- **WHEN** a test reads a file in one of this repository's scopes
- **THEN** it carries that scope's tag, or every run of the tests fails it, naming the test, the file and the tag

### Requirement: The guard's tests run on every OS only when what they test changes
On a pull request, the guard's tests on each supported OS and Python version SHALL run when it changes a path they
depend on: a file the guard delivers, the guard's tests and their shared fixtures, the check-paths declaration, the
Python project's files, or the CI workflow. Otherwise they SHALL be skipped. One required `guard tests` check SHALL
report their result either way.

#### Scenario: A pull request that changes the guard
- **WHEN** a pull request changes `scripts/guard.py`, a file under `.githooks/`, or a `test_guard_*.py` test
- **THEN** every guard-tests leg runs, and `guard tests` passes only if every leg passed

#### Scenario: A pull request that doesn't
- **WHEN** a pull request changes only `tofu/dns.json`, `scripts/tofu.py` and files under `openspec/`
- **THEN** no guard-tests leg runs, and `guard tests` reports success

#### Scenario: A failing or cancelled leg
- **WHEN** a guard-tests leg fails or is cancelled on a pull request that needs them
- **THEN** `guard tests` fails, naming the result

#### Scenario: The decision itself fails
- **WHEN** the job that decides whether the guard's tests are needed fails
- **THEN** every leg runs, as if they were needed

#### Scenario: A delivered guard file isn't in the list
- **WHEN** the guard delivers a file that the list of paths the guard's tests depend on doesn't cover
- **THEN** this repository's tests fail, naming the file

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

### Requirement: A plan too long to show is cut on purpose, never silently
Wherever CI shows a plan with a size limit, the pull request's plan comment and the run summary of `main`'s plan, the
plan SHALL be shown whole when it fits. When it doesn't, it SHALL be cut at a line boundary, below the limit, with a
note that it is truncated, how much is shown, and a link to the full plan. Every resource change line and the `Plan:`
line SHALL be listed in full above the cut. A plan SHALL never be cut without that note.

#### Scenario: A plan that fits is shown whole
- **WHEN** a pull request's plan fits within the comment's limit
- **THEN** the comment holds the whole plan and no truncation note

#### Scenario: A plan over the limit is cut at a line, with the summary kept
- **WHEN** a pull request's plan is longer than the comment's limit
- **THEN** the comment stays under GitHub's limit, lists every resource change and the `Plan:` line above the plan,
  shows the plan up to the end of a whole line, says it is truncated and how many of its lines and bytes are shown,
  and links to the full plan

#### Scenario: The full plan is reachable from the comment
- **WHEN** a reader follows the link in a truncated plan comment
- **THEN** they reach the whole plan made by that run

#### Scenario: The plan for approval is cut the same way
- **WHEN** the plan of `main` is longer than the run summary's limit
- **THEN** the run summary lists every resource change and the `Plan:` line, shows the plan cut at a line with the
  truncation note, and links to the full plan

#### Scenario: A summary that can't fit fails the step
- **WHEN** the resource change lines and the `Plan:` line alone don't fit within the limit
- **THEN** the step fails, naming the limit, and posts nothing with any of them left out

### Requirement: A plan identifies a file it writes by its content's hash, not its content
A plan SHALL NOT print the content of a file OpenTofu writes into a repository, such as the guard's delivered files
and the files of `troupe-run/.github`. It SHALL show that file's resource as changing, and the commit message it
plans SHALL carry the hash of the content it writes, so a reader can tell which content each change delivers. The
content is reviewed in the pull request's diff of its source.

#### Scenario: A changed source shows its hash, not its content
- **WHEN** a pull request changes the source of a delivered file
- **THEN** its plan shows each delivery of that file as an update, with the commit message's content hash going from
  old to new, and no line of the file's content

#### Scenario: A drifted file is shown being restored, without its content
- **WHEN** a delivered file is changed in a target repository outside OpenTofu
- **THEN** the next plan shows that file's resource as an update that restores it, and prints neither the target's
  content nor the source's

#### Scenario: Hiding the content is a one-off update that prints no content
- **WHEN** the plan that first hides file content runs, and no source has changed
- **THEN** it shows each file resource as an in-place update whose only change is `content` becoming
  `(sensitive value)`, with OpenTofu's note that the value is unchanged; it prints no file's content, and no
  `commit_message` changes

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

### Requirement: CI tests the merge queue's commit in full
This repository's tests (the `check` and `guard tests` jobs) SHALL run once for each commit the merge queue tests,
in full, whatever paths the queued pull requests changed, as they do on a push to `main`.

#### Scenario: A queued pull request is tested on top of main
- **WHEN** a pull request that changes only documentation joins this repository's merge queue
- **THEN** CI runs the full check and every guard-tests leg on the queue's commit, and each reports there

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

### Requirement: A commit the merge queue passed isn't tested again on main
On a push to `main`, when CI's own merge-queue run on that exact commit succeeded, the `check` job and every
guard-tests leg SHALL be skipped, `guard tests` SHALL report success, and CI's run SHALL succeed, so the plan of
`main` follows it as after any green run. Otherwise, or when that run can't be read, they SHALL run in full, and a
read that fails SHALL NOT fail CI's run by itself.

#### Scenario: A merge through the queue
- **WHEN** the merge queue passes a group and lands its commit on `main`
- **THEN** CI's push run on that commit skips `check` and every guard-tests leg, `guard tests` reports success, the
  run succeeds, and the plan of `main` starts

#### Scenario: A commit the queue didn't pass
- **WHEN** a commit that changes more than the state file reaches `main` with no successful merge-queue run of CI on
  it
- **THEN** CI runs the full check and every guard-tests leg on it

#### Scenario: The queue's run on that commit failed
- **WHEN** CI's merge-queue run on the commit concluded anything but success
- **THEN** CI runs the full check and every guard-tests leg on it

#### Scenario: The queue's run is still finishing
- **WHEN** CI's merge-queue run on the commit hasn't completed when the push run asks
- **THEN** the push run waits for it, for a bounded time, and then decides as above; one that still hasn't completed
  runs everything

#### Scenario: The queue's run can't be read
- **WHEN** the read of CI's runs on the commit fails
- **THEN** CI runs the full check and every guard-tests leg, the run annotates the failed read as a warning, and the
  run's result is the tests' result

#### Scenario: A scheduled or manual plan after a skipped run
- **WHEN** a scheduled or manual plan of `main` waits for CI on a commit whose push run skipped its tests
- **THEN** it finds that run green and plans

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

### Requirement: The check runs its tests in parallel workers
This repository's check SHALL run its tests in a fixed number of parallel worker processes, set in one named place,
and never more than the machine's CPUs. A full or scoped check SHALL run the same tests it would in one process.

#### Scenario: The full check's tests
- **WHEN** `scripts/check.py` runs on a machine with at least as many CPUs as the named worker count
- **THEN** its tests run in that many worker processes

#### Scenario: A machine with fewer CPUs
- **WHEN** `scripts/check.py` runs where there are fewer CPUs than the named worker count
- **THEN** its tests run in one worker per CPU

#### Scenario: A scoped check's tests
- **WHEN** `scripts/check.py --scope dns` runs
- **THEN** the tests tagged `dns` run in parallel workers, and they are the same tests a run in one process selects

### Requirement: The check lints the OpenTofu configuration
The check SHALL run `tflint` over the OpenTofu configuration, with its rules declared in one file in this repository,
locally and in CI's `check` job, and SHALL fail when it reports a finding. A rule turned off, or a finding accepted,
SHALL be recorded in that file with its reason.

#### Scenario: A finding fails the check
- **WHEN** a change adds a variable to `tofu/` that nothing uses
- **THEN** `scripts/check.py` fails at the `tflint` gate, naming the file, the line and the rule

#### Scenario: The configuration as it is passes
- **WHEN** the check runs on `main` after this change
- **THEN** `tflint` reports no finding

### Requirement: CI always runs tflint; a local check may go without it
CI SHALL install the `tflint` version the rules file names, and the check in GitHub Actions SHALL fail when `tflint` is
missing. A local check without `tflint` SHALL say the gate is skipped and how to install it, and run the other gates.

#### Scenario: tflint isn't installed in CI
- **WHEN** the check runs in GitHub Actions with no `tflint` on the PATH
- **THEN** it fails before any gate runs, naming `tflint`

#### Scenario: tflint isn't installed locally
- **WHEN** the check runs outside GitHub Actions with no `tflint` on the PATH
- **THEN** it prints that the `tflint` gate is skipped and the command that installs it, and runs every other gate

#### Scenario: An installed tflint that fails
- **WHEN** `tflint` is installed locally and reports a finding
- **THEN** the check fails at the `tflint` gate, as in CI

#### Scenario: CI's version drifts from the declared one
- **WHEN** the version CI installs and the version the rules file names differ
- **THEN** this repository's tests fail, naming both

### Requirement: The check job runs the coverage and audit gates
This repository's `check` job SHALL run on Linux with the newest supported Python (spec: python-pin) and SHALL run
the dependency-audit gate (spec: quality-gates) with the check, against the base of the pull request or merge group it
tests. It SHALL run the coverage gate only when the list names this repository (spec: mutation-testing), and never in
a scoped check. Guard legs SHALL cover Linux on each supported version the `check` job doesn't.

#### Scenario: A ready pull request's check
- **WHEN** a ready pull request changing `scripts/oob.py` is tested
- **THEN** the `check` job runs the full check on Python 3.15, including the complexity and audit gates, against the
  pull request's base, and says coverage isn't measured in this repository

#### Scenario: A scoped check skips coverage
- **WHEN** a pull request changes only `tofu/dns.json`
- **THEN** the `check` job runs the scoped check, its complexity and audit gates, and measures no coverage

#### Scenario: Linux is tested on the supported Python
- **WHEN** a pull request runs the guard's legs with 3.15 the one supported Python
- **THEN** the `check` job tests Linux on 3.15, no guard leg runs on Linux, and none runs on 3.14; during a transition
  to 3.16, the `check` job runs on 3.16 and a guard leg tests Linux on 3.15

### Requirement: The delivery preview is a required check that reports on every run
CI SHALL run the delivery preview (spec: guard-delivery) on each ready pull request, in the merge queue, and on
each push to `main`. One required `delivery preview` check SHALL report its result on every run. It passes when
every changed target's checks passed, or when no target would change.

#### Scenario: A draft
- **WHEN** a draft pull request changes `scripts/guard.py`
- **THEN** no target's checks run until it's marked ready

#### Scenario: A pull request that changes no delivered file
- **WHEN** a ready pull request changes only files under `openspec/`
- **THEN** `delivery preview` reports success

#### Scenario: A target's checks fail
- **WHEN** troupe's checks fail during the preview
- **THEN** `delivery preview` fails, naming troupe

#### Scenario: A target's job never got a runner
- **WHEN** a target's preview job fails because GitHub never gave it a runner
- **THEN** `delivery preview` names that as capacity, as `guard tests` does (spec: runner-capacity)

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
