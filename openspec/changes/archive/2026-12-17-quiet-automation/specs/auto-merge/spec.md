# Spec Delta

## MODIFIED Requirements

### Requirement: The evaluator runs on events and on a backstop
The evaluator SHALL run when a CI, `guard` or review run that can change a verdict completes, or a pull request's
`hold` label changes, in troupe, infrastructure, website or claude-plugins, and on a 15-minute schedule as a
best-effort backstop, which GitHub may start late or not at all. Each run SHALL judge every open pull request in
those four repositories.

#### Scenario: A conversation is resolved
- **WHEN** the last open conversation on a qualifying pull request is resolved, which starts no workflow
- **THEN** the next run, started by an event in any of the four repositories or by the schedule, judges it and
  queues it

#### Scenario: CI completes in troupe
- **WHEN** CI completes on a troupe pull request
- **THEN** troupe's dispatcher starts the evaluator, which judges that pull request

#### Scenario: CI completes in claude-plugins
- **WHEN** CI completes on a claude-plugins pull request
- **THEN** claude-plugins's dispatcher starts the evaluator, which judges that pull request

#### Scenario: The schedule starts late
- **WHEN** GitHub starts the 15-minute schedule hours late, or skips it
- **THEN** nothing else in the evaluator changes, and the next run judges every open pull request

## ADDED Requirements

### Requirement: A completed run starts the evaluator only when it can change a verdict
A CI, `guard` or review run SHALL start the evaluator when it passes or fails on a pull request or a push, and when
a merge-queue run concludes anything but passed or skipped, since that's how a drop reaches the re-queue path. A
pull request's or push's run that was cancelled or skipped, and a merge-queue run that passed or skipped, SHALL NOT
start it. The choice SHALL be made from the event, before a job starts.

#### Scenario: CI passes on a pull request
- **WHEN** CI concludes `success` on a pull request
- **THEN** the evaluator runs

#### Scenario: guard passes on a push to a pull request's branch
- **WHEN** `guard` concludes `success` on a push to a branch, which is where its required check can come from
- **THEN** the evaluator runs

#### Scenario: A run cancelled by a newer push
- **WHEN** a pull request's CI run concludes `cancelled`
- **THEN** the evaluator doesn't run for it; the newer push's run starts it when it completes

#### Scenario: The review skips a comment that isn't a reply
- **WHEN** a review run started by a comment concludes `skipped`
- **THEN** the evaluator doesn't run for it

#### Scenario: A merge-queue run fails
- **WHEN** CI concludes `failure` or `cancelled` in a merge group
- **THEN** the evaluator runs, and judges the drop on the re-queue path

#### Scenario: A merge-queue run passes
- **WHEN** `guard` concludes `success`, or the review concludes `skipped`, in a merge group
- **THEN** the evaluator doesn't run for it

### Requirement: Only a hold label change starts the evaluator
A pull request's label change SHALL start the evaluator only when the label is `hold`, the one pull-request label
it reads. The choice SHALL be made from the event, before a job starts.

#### Scenario: The owner adds hold
- **WHEN** the owner adds `hold` to a pull request the App queued
- **THEN** the evaluator runs, and takes the pull request out of the queue

#### Scenario: The App labels a pull request it queued
- **WHEN** the App adds `auto-merged`, or Dependabot adds `dependencies`
- **THEN** the evaluator doesn't run for it

### Requirement: An event that starts no evaluation never displaces one that does
Only a run whose judge job starts SHALL enter the evaluator's concurrency group. A run whose job is skipped SHALL NOT
cancel or replace a pending run that would judge.

#### Scenario: A skipped event while a run waits
- **WHEN** an evaluator run waits behind one in progress, and a cancelled CI run then completes
- **THEN** the waiting run still judges, and the run for the cancelled CI run is skipped
