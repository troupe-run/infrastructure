## ADDED Requirements

### Requirement: A refused queueing doesn't count as queued
When GitHub refuses to queue a pull request and it isn't in the queue, the evaluator SHALL correct its record of that
head to say the queueing failed and why, and a later run SHALL be free to queue that head again, updating the same
record rather than posting another. If the record can't be corrected, the head SHALL count as queued.

#### Scenario: GitHub refuses the queueing
- **WHEN** GitHub refuses to queue a qualifying pull request, saying a required check is expected
- **THEN** the App's comment for that head says the queueing failed and why, no `auto-merged` label is added, and the
  run is red

#### Scenario: The next run
- **WHEN** a later run finds the same head qualifying, with the App's failed record for it
- **THEN** the pull request is queued, and that comment, not a new one, becomes its "queued" record

#### Scenario: The record can't be corrected
- **WHEN** the queueing is refused and the App's comment can't be changed
- **THEN** the record still says "queued", no later run queues that head, and the run's error says re-queueing it is
  the owner's

#### Scenario: Refused, but in the queue
- **WHEN** the queueing reports an error and the pull request is in the queue all the same
- **THEN** it counts as queued: the record stays "queued" and the `auto-merged` label is added

### Requirement: Only a workflow's newest run reports its checks
A required check SHALL count only from the newest run of its workflow for the head and the pull-request event, as
GitHub enforces when it queues. A check reported only by a run that a newer run of the same workflow has superseded
SHALL count as not yet reported.

#### Scenario: Judged just after being marked ready
- **WHEN** a pull request's draft run of CI reported `check` as skipped, and the run that marking it ready started
  hasn't reported `check` yet
- **THEN** it isn't queued yet: `check` hasn't reported in CI's newest run

#### Scenario: The newest run reports
- **WHEN** the newest run of CI reports `check` as passed on the head
- **THEN** that check counts as passed, whatever an older run reported
