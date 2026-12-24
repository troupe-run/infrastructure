## ADDED Requirements

### Requirement: A no-runner drop past 4 re-queues is re-queued hourly for 24 hours
Once a head has had its 4 immediate re-queues for no runner, the evaluator SHALL re-queue it after a later drop for no
runner only, at least 60 minutes after its previous re-queue and less than 24 hours after its first re-queue. Until
a drop is due, the evaluator SHALL write no record row for it, and a later run SHALL judge it again.

#### Scenario: A fifth drop in a long outage
- **WHEN** troupe#908's head, first re-queued for no runner at 01:25 and for the 4th time at 02:00, is dropped
  for no runner again at 02:40
- **THEN** it isn't re-queued on that run, no row is written, and the run's line says it's re-queued after 03:00

#### Scenario: The drop falls due
- **WHEN** the evaluator runs at 03:07 and nothing else about that head has changed
- **THEN** it's re-queued, and the record's row says it's an hourly re-queue, and until when

#### Scenario: A pull request past 24 hours
- **WHEN** a head first re-queued for no runner 24 hours ago is dropped for no runner again
- **THEN** it isn't re-queued, and the comment says the cap is reached and gives
  `gh pr merge <n> -R <repo> --auto --rebase`

#### Scenario: A real failure while waiting
- **WHEN** a head waiting for its next hourly re-queue gets a group whose test failed, or a new push, or `hold`
- **THEN** it isn't re-queued, as for any drop

## MODIFIED Requirements

### Requirement: A head is re-queued at most its cause's cap
The evaluator SHALL re-queue a given head at most 4 times at once for no runner, then hourly as below, and at most 2
times for a flaky leg, counted apart, and SHALL act on each dropped merge group at most once. A group with a flaky leg
counts as flaky. Past a cause's cap it SHALL NOT re-queue for that cause, and re-queueing is the owner's. The safe-PR
rule SHALL NOT queue a head that has a re-queue record.

#### Scenario: A fifth capacity drop
- **WHEN** a head the App re-queued 4 times for no runner is dropped for no runner again, 24 hours or more after its
  first re-queue
- **THEN** it isn't re-queued, and the comment says the cap is reached and gives
  `gh pr merge <n> -R <repo> --auto --rebase`

#### Scenario: A fifth capacity drop within 24 hours
- **WHEN** a head the App re-queued 4 times for no runner is dropped for no runner again, an hour after its previous
  re-queue and 3 hours after its first
- **THEN** it's re-queued

#### Scenario: A third drop
- **WHEN** troupe#789's head, re-queued twice for no runner, is dropped for no runner a third and a fourth time in
  the same outage
- **THEN** it's re-queued each time, 3 of 4 and 4 of 4

#### Scenario: A third flaky drop
- **WHEN** a head the App re-queued twice for a flaky leg is dropped for a flaky leg again
- **THEN** it isn't re-queued, and the comment says the flaky-leg cap is reached and gives the command

#### Scenario: A capacity drop after the flaky cap
- **WHEN** a head past its flaky-leg cap, with no runner re-queues, is dropped for no runner
- **THEN** it's re-queued

#### Scenario: Two runs after one drop
- **WHEN** the evaluator runs twice after one drop, before the queue has picked the pull request up
- **THEN** it's re-queued once

#### Scenario: A dry-run drop, then the switch turns on
- **WHEN** a drop was recorded under `AUTO_MERGE=dry-run`, and the repository's switch is then `on`
- **THEN** that drop isn't re-queued, the safe-PR rule doesn't queue that head either, and the dry-run row counts
  toward its cause's cap

#### Scenario: A record from before causes
- **WHEN** a head's record has rows written before causes were recorded
- **THEN** they count as no runner

#### Scenario: Past the cap, by the safe-PR rule
- **WHEN** a head past a cap qualifies under the safe-PR rule
- **THEN** it isn't queued, and re-queueing it is the owner's

#### Scenario: A real failure after a re-queue
- **WHEN** a head the App re-queued is dropped again because a test failed that isn't a flaky leg
- **THEN** it isn't queued again on that head

#### Scenario: A new push
- **WHEN** a pull request re-queued up to its caps gets a new head
- **THEN** the new head starts with no re-queues counted
