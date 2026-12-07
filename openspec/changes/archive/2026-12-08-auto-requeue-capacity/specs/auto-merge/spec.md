# Spec Delta

## MODIFIED Requirements

### Requirement: A head is queued at most once
The evaluator SHALL queue a given head SHA of a pull request at most once. A head that left the queue without
merging SHALL stay out until a person queues it, or a new push gives a new head. A merge-queue drop for runner
capacity only is the exception, re-queued as "A merge-queue drop for runner capacity only is re-queued" says.

#### Scenario: The owner takes it out of the queue
- **WHEN** the owner removes a pull request the App queued from the queue
- **THEN** no later run queues it again on that head

#### Scenario: The queue drops it
- **WHEN** the merge queue drops the pull request because a check in its group failed its tests
- **THEN** it isn't queued again on that head, and re-queueing it is the owner's

## ADDED Requirements

### Requirement: A merge-queue drop for runner capacity only is re-queued
When the merge queue last removed an open pull request for failed checks, and every run of that merge group has
finished and each that didn't pass did so only for jobs that never got a runner (spec: runner-capacity), and no
other check on the group failed, the evaluator SHALL re-queue it, whoever queued it. It SHALL judge the group's runs itself, from GitHub's API, and SHALL NOT act on
a comment.

#### Scenario: troupe#708's drop
- **WHEN** troupe#708's merge group's CI run failed only because `check (macos-latest, Python 3.14)` never got a
  runner and `check` named it as capacity, `guard` passed and `claude review` was skipped
- **THEN** the next run re-queues #708

#### Scenario: A real failure in the group
- **WHEN** one run of the dropped group has a job that ran and failed, beside a leg that never started
- **THEN** it isn't re-queued

#### Scenario: A check that isn't a workflow's job failed
- **WHEN** the group lost a leg to capacity, and its DCO check failed
- **THEN** it isn't re-queued

#### Scenario: A group still running
- **WHEN** one run of the dropped group hasn't finished
- **THEN** it isn't re-queued on this run, and a later run judges it again

#### Scenario: Queued by the owner
- **WHEN** the owner queued the pull request by hand, it doesn't pass the safe-PR rule, and its group was dropped for
  capacity only
- **THEN** it's re-queued

#### Scenario: Taken out by a person
- **WHEN** the owner removed the pull request from the queue, rather than the queue removing it for failed checks
- **THEN** it isn't re-queued

#### Scenario: A comment claiming a capacity drop
- **WHEN** a pull request has a comment saying it was dropped for runner capacity, but its group's runs show a test
  failure
- **THEN** it isn't re-queued

### Requirement: Only the head that was queued is re-queued
The evaluator SHALL re-queue only when nothing was force-pushed since the queueing and the pull request's commits
(author, date and message) and changes match the dropped merge group's, and SHALL queue that head by its SHA. A pull request that is a draft, has the `hold` label,
conflicts with main, or doesn't match SHALL NOT be re-queued; when it doesn't match, the run's summary SHALL say so.

#### Scenario: A push after the drop
- **WHEN** a commit is pushed to the pull request after its group was dropped for capacity
- **THEN** it isn't re-queued, and queueing the new head is the owner's, or the safe-PR rule's

#### Scenario: An amended commit
- **WHEN** the pull request's last commit is amended after the drop, keeping its message and date but changing a file
- **THEN** it isn't re-queued

#### Scenario: A rebase after the drop
- **WHEN** the pull request is rebased onto a newer main after the drop, changing nothing else
- **THEN** it isn't re-queued, since the head isn't the one that was queued

#### Scenario: Held
- **WHEN** the owner adds `hold` to a pull request dropped for capacity
- **THEN** it isn't re-queued

### Requirement: A head is re-queued for capacity at most twice
The evaluator SHALL re-queue a given head for runner capacity at most 2 times, and SHALL act on each dropped merge
group at most once. When a head dropped for capacity has been re-queued twice, it SHALL NOT be re-queued again, and
re-queueing it is the owner's. The safe-PR rule SHALL NOT queue a head that has a re-queue record either.

#### Scenario: A third drop
- **WHEN** a head the App re-queued twice for capacity is dropped for capacity a third time
- **THEN** it isn't re-queued, and the comment says the cap is reached and gives
  `gh pr merge <n> -R <repo> --auto --rebase`

#### Scenario: Two runs after one drop
- **WHEN** the evaluator runs twice after one capacity drop, before the queue has picked the pull request up
- **THEN** it's re-queued once

#### Scenario: A dry-run drop, then the switch turns on
- **WHEN** a drop was recorded under `AUTO_MERGE=dry-run`, and the repository's switch is then `on`
- **THEN** that drop isn't re-queued, the safe-PR rule doesn't queue that head either, and the dry-run row counts as
  one of the 2

#### Scenario: Past the cap, by the safe-PR rule
- **WHEN** a head past the cap qualifies under the safe-PR rule
- **THEN** it isn't queued, and re-queueing it is the owner's

#### Scenario: A real failure after a re-queue
- **WHEN** a head the App re-queued for capacity is dropped again because a test failed
- **THEN** it isn't queued again on that head

#### Scenario: A new push
- **WHEN** a pull request re-queued twice for capacity gets a new head
- **THEN** the new head starts with no re-queues counted

### Requirement: A capacity re-queue records what was done
For each head it acts on for runner capacity, the App SHALL keep one comment on the pull request, updated on each
drop, saying what it did: re-queued (and which of the 2), the cap reached, or GitHub refused (and what GitHub said).
When it didn't re-queue, the comment SHALL give the command to re-queue by hand. A refused re-queue SHALL count
toward the cap.

#### Scenario: The first re-queue
- **WHEN** a pull request is re-queued for capacity for the first time on its head
- **THEN** its comment says it was re-queued, 1 of 2, and links the dropped group's runs

#### Scenario: GitHub refuses the re-queue
- **WHEN** GitHub refuses to queue the pull request
- **THEN** the comment says so, with GitHub's words and the command, the run is red, and that drop isn't retried

### Requirement: A capacity re-queue follows the repository's switch
The evaluator SHALL re-queue for runner capacity only where the repository's `AUTO_MERGE` is `on`. In `dry-run` it
SHALL record that it would have re-queued, in the same comment, and queue nothing. With `off` it SHALL do nothing.

#### Scenario: Dry-run
- **WHEN** `AUTO_MERGE=dry-run` and a pull request's group was dropped for capacity only
- **THEN** it isn't queued, and its comment says it would have been re-queued
