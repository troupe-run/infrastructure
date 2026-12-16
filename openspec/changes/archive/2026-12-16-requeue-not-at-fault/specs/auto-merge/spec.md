## RENAMED Requirements

- FROM: `### Requirement: A head is re-queued for capacity at most twice`
- TO: `### Requirement: A head is re-queued at most its cause's cap`

- FROM: `### Requirement: A capacity re-queue records what was done`
- TO: `### Requirement: A re-queue records what was done`

- FROM: `### Requirement: A capacity re-queue follows the repository's switch`
- TO: `### Requirement: A re-queue follows the repository's switch`

## MODIFIED Requirements

### Requirement: A head is queued at most once
The evaluator SHALL queue a given head SHA of a pull request at most once. A head that left the queue without
merging SHALL stay out until a person queues it, or a new push gives a new head. A merge-queue drop that isn't the
pull request's fault is the exception, re-queued as "A merge-queue drop for runner capacity only is re-queued" and
"A merge-queue drop for a flaky leg is re-queued" say.

#### Scenario: The owner takes it out of the queue
- **WHEN** the owner removes a pull request the App queued from the queue
- **THEN** no later run queues it again on that head

#### Scenario: The queue drops it
- **WHEN** the merge queue drops the pull request because a check in its group failed its tests
- **THEN** it isn't queued again on that head, and re-queueing it is the owner's

### Requirement: A merge-queue drop for runner capacity only is re-queued
When the merge queue last removed an open pull request for failed checks, and every run of that merge group has
finished and each that didn't pass did so only for jobs that never got a runner (spec: runner-capacity), and no
other check on the group failed, the evaluator SHALL re-queue it, whoever queued it. It SHALL judge the group's runs itself, from GitHub's API, and SHALL NOT act on
a comment.

#### Scenario: troupe#708's drop
- **WHEN** troupe#708's merge group's CI run failed only because `check (macos-latest, Python 3.14)` never got a
  runner and `check` named it as capacity, `guard` passed and `claude review` was skipped
- **THEN** the next run re-queues #708

#### Scenario: GitHub reports the legs abandoned
- **WHEN** troupe#789's fourth group failed because `check (macos-latest, Python 3.14)` never got a runner, and
  `check` failed saying the legs' result was `abandoned` and naming the leg as capacity
- **THEN** it's re-queued for no runner

#### Scenario: A real failure in the group
- **WHEN** one run of the dropped group has a job that ran and failed, and isn't a flaky leg, beside a leg that never
  started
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

#### Scenario: Dropped for a conflict
- **WHEN** the merge queue removed the pull request because it conflicts with main
- **THEN** it isn't re-queued

#### Scenario: A comment claiming a capacity drop
- **WHEN** a pull request has a comment saying it was dropped for runner capacity, but its group's runs show a test
  failure
- **THEN** it isn't re-queued

### Requirement: Only the head that was queued is re-queued
The evaluator SHALL re-queue only when nothing was force-pushed since the queueing and the pull request's commits
(author, date and message) and changes (each file's status, rename, and added and removed lines, context lines
aside) match the dropped merge group's, and SHALL queue that head by its SHA. A draft, a pull request with `hold`,
one that conflicts with main, or one that doesn't match SHALL NOT be re-queued; when it doesn't match, the run's
summary SHALL say so.

#### Scenario: A push after the drop
- **WHEN** a commit is pushed to the pull request after its group was dropped
- **THEN** it isn't re-queued, and queueing the new head is the owner's, or the safe-PR rule's

#### Scenario: An amended commit
- **WHEN** the pull request's last commit is amended after the drop, keeping its message and date but changing a file
- **THEN** it isn't re-queued

#### Scenario: A rebase after the drop
- **WHEN** the pull request is rebased onto a newer main after the drop, changing nothing else
- **THEN** it isn't re-queued, since the head isn't the one that was queued

#### Scenario: Main changed a line beside the change
- **WHEN** infrastructure#561's second group was built on a main that had changed a context line of its patch, and
  its added and removed lines are the pull request's
- **THEN** it matches, and it's re-queued

#### Scenario: Held
- **WHEN** the owner adds `hold` to a pull request whose group was dropped
- **THEN** it isn't re-queued

### Requirement: A head is re-queued at most its cause's cap
The evaluator SHALL re-queue a given head at most 4 times for no runner and at most 2 times for a flaky leg, counted
apart, and SHALL act on each dropped merge group at most once. A group with a flaky leg counts as flaky. Past a
cause's cap it SHALL NOT re-queue for that cause, and re-queueing is the owner's. The safe-PR rule SHALL NOT queue a
head that has a re-queue record.

#### Scenario: A fifth capacity drop
- **WHEN** a head the App re-queued 4 times for no runner is dropped for no runner again
- **THEN** it isn't re-queued, and the comment says the cap is reached and gives
  `gh pr merge <n> -R <repo> --auto --rebase`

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

### Requirement: A re-queue records what was done
For each head it acts on for a drop that isn't its fault, the App SHALL keep one comment on the pull request,
updated on each drop, saying what it did: re-queued (and which of its cause's cap), the cap reached, or GitHub
refused (and what GitHub said). When it didn't re-queue, the comment SHALL give the command to re-queue by hand. A
refused re-queue SHALL count toward the cap.

#### Scenario: The first re-queue
- **WHEN** a pull request is re-queued for no runner for the first time on its head
- **THEN** its comment says it was re-queued, 1 of 4, and links the dropped group's runs

#### Scenario: GitHub refuses the re-queue
- **WHEN** GitHub refuses to queue the pull request
- **THEN** the comment says so, with GitHub's words and the command, the run is red, and that drop isn't retried

### Requirement: A re-queue follows the repository's switch
The evaluator SHALL re-queue a drop that isn't the pull request's fault only where the repository's `AUTO_MERGE` is
`on`. In `dry-run` it SHALL record that it would have re-queued, in the same comment, and queue nothing. With `off`
it SHALL do nothing.

#### Scenario: Dry-run
- **WHEN** `AUTO_MERGE=dry-run` and a pull request's group was dropped for no runner only
- **THEN** it isn't queued, and its comment says it would have been re-queued

## ADDED Requirements

### Requirement: A merge-queue drop for a flaky leg is re-queued
Under the same conditions as a capacity drop, the evaluator SHALL re-queue a group whose every unpassed job either
never got a runner, or failed and passed under the same name in the latest attempt of the same workflow's run on the
pull request's head. Each such failed matrix leg needs another leg of its job passed in the group; a failed job with
no legs counts only beside a leg judged so.

#### Scenario: troupe#771's first drop
- **WHEN** a group's `check (windows-latest, Python 3.14, shard 2/2)`, `check (macos-latest, Python 3.15)` and `check`
  failed, each passed on the pull request's head, and the other `check` legs passed in the group
- **THEN** it's re-queued for a flaky leg

#### Scenario: A leg that failed on the head too
- **WHEN** a leg failed in the group and its same-named job also failed on the pull request's head
- **THEN** it isn't re-queued

#### Scenario: Every leg of the job failed
- **WHEN** every leg of a matrix job failed in the group, though each passed on the head
- **THEN** it isn't re-queued

#### Scenario: A job with no legs failed alone
- **WHEN** a job with no matrix failed in the group, passed on the head, and no leg failed
- **THEN** it isn't re-queued

#### Scenario: The head's run can't be judged
- **WHEN** the head has no finished run of the failed job's workflow, or its jobs can't be read
- **THEN** it isn't re-queued

### Requirement: A re-queue names its cause
The run's line and the App's comment row for each drop it acts on SHALL name the cause: no runner, with the legs
that never got one, whether or not GitHub reported the legs `abandoned`; or a flaky leg, with the legs that failed in
the group and passed on the head.

#### Scenario: A flaky re-queue
- **WHEN** a group is re-queued for a flaky leg
- **THEN** the run's line and the comment's row say "flaky" and name each leg that failed in the group and passed on
  the head

#### Scenario: An abandoned re-queue
- **WHEN** troupe#789's fourth group is re-queued, whose aggregate failed on the legs' result `abandoned`
- **THEN** the row says no runner and names `check (macos-latest, Python 3.14)`
