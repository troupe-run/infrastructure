# ci-checks Specification

## Purpose

What CI tests on a change, and when: the check's legs and gates, the checks a change's paths need, the guard's
legs on every OS, the merge queue's commit, draft pull requests and the delivery preview. Which paths a scope is read
from is `ci-paths`; planning and applying the org is `ci-apply`.

## Requirements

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
