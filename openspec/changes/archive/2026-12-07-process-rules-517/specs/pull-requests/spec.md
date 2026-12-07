## ADDED Requirements

### Requirement: The workflow says what a bypass merge needs first
The workflow docs SHALL say that a bypass merge skips the merge queue's run, so before the owner bypasses the queue
for a pull request, its worker rebases it onto `main`, runs the full check on that head, and CI passes on that head.
A worker asking the owner for a bypass SHALL say that all three are done.

#### Scenario: A worker asks for a bypass
- **WHEN** a worker's pull request is to be merged by the owner bypassing the merge queue
- **THEN** the docs have already told it to rebase onto the current `main`, run the full check, and wait for CI to
  pass on that head before asking

#### Scenario: CI hasn't passed on the rebased head
- **WHEN** the worker has rebased and pushed, but CI on the new head is still running or failed
- **THEN** the docs say the pull request isn't ready for a bypass, since the queue's run that would have caught it is
  skipped

### Requirement: The workflow says how to wait on a branch with an older guard
The workflow docs SHALL say that a session waits for a pull request's events with `gh event listen` rather than
polling, that the guard runs from the worktree's own `scripts/guard.py`, so a branch from before the change that
allows `gh event listen` (infrastructure 63161f75; troupe's delivery cfffcde9) refuses it, and that on such a branch the
session polls instead, every 60 to 90 seconds, and doesn't rebase only to get the newer guard.

#### Scenario: The guard refuses gh event listen on an old branch
- **WHEN** a worker's branch predates the guard change and the guard refuses `gh event listen`
- **THEN** the docs tell it to poll at 60 to 90 seconds rather than rebase for this alone, and the refusal isn't a
  reason to ask the owner

### Requirement: The workflow links to the flake hunt's limits
The workflow docs SHALL say, where they describe the full-check slot, that a flaky-test hunt in troupe runs only with
`scripts/flake_hunt.py`, under that slot, and SHALL link to troupe's `contributing/flake-hunt.md` for its limits
(`--load` of 2, never more than 4, one hunt at a time, no load made by hand). The limits themselves SHALL be stated in
one place, troupe's doc.

#### Scenario: A worker wants to hunt a flaky test
- **WHEN** a worker in troupe needs to reproduce a flake under load
- **THEN** the workflow docs point it to the flake hunt and its limits, and the limits it reads there are the only copy

### Requirement: In infrastructure, nothing is pushed after the owner approves a pull request's plan
The workflow docs SHALL say that in this repository, once the owner has approved a pull request's plan, its worker
pushes nothing more to it, since each push asks for a new approval. They SHALL say what comes first (archive, the
full check, every task's evidence), how to get a plan as evidence without pushing, and what a late nit gets instead.

#### Scenario: A nit after the approval
- **WHEN** Claude's review posts a nit after the owner approved the pull request's plan
- **THEN** the docs tell the worker to reply on the thread naming a follow-up issue, open that issue on the board, and
  push nothing

#### Scenario: A task needs a plan as evidence
- **WHEN** a task's evidence is a plan and the worker can't run one locally
- **THEN** the docs tell it to ask the owner to run `uv run scripts/tofu.py plan` in its worktree, rather than push and
  use CI's plan

#### Scenario: Ready with evidence missing
- **WHEN** a worker is about to mark a pull request ready whose plan will wait for the owner
- **THEN** the docs have already told it to archive, run the full check and record all evidence first
