## ADDED Requirements

### Requirement: A job that never started never passes a check
A check that judges other jobs SHALL fail while any of them never started, however long ago it was first missed and
however many attempts it took. Nothing SHALL count a never-started job as a pass, in any event, merge groups included.
A pull request SHALL merge only once a runner has run every job its required checks judge.

#### Scenario: Twelve hours without a macOS runner
- **WHEN** troupe#908's macOS leg has never got a runner, on any attempt, for 12 hours
- **THEN** `check` still fails, and names the leg as runner capacity

#### Scenario: The leg runs at last
- **WHEN** a later attempt of that run gets a runner for the leg, and its tests pass
- **THEN** `check` passes

### Requirement: A run is re-run at once up to its third attempt, while it's the newest
When a run completes, the re-running workflow SHALL re-run it at once only up to attempt 3, and only while no newer
run of the same workflow exists for the same branch and event. From attempt 3 on, the summary SHALL say that the
hourly re-runs take over, and until when.

#### Scenario: The second attempt
- **WHEN** attempt 2 of a pull request's run fails only because a leg never started
- **THEN** it's re-run at once as attempt 3, and the summary says "attempt 3 of 3"

#### Scenario: The third attempt
- **WHEN** attempt 3 of a run that started at 12:15 fails only because a leg never started
- **THEN** it isn't re-run at once, and the summary says it's re-run hourly until 12:15 the next day

#### Scenario: A superseded run
- **WHEN** a pull request's run fails only because a leg never started, but a newer run of that workflow exists for
  the same branch
- **THEN** it isn't re-run

#### Scenario: Main's push run
- **WHEN** CI's run of a push to main fails only because a leg never started, and it's main's newest CI run
- **THEN** it's re-run

### Requirement: A run that lost a job to capacity is re-run hourly for 24 hours
An hourly sweep SHALL re-run a run's failed jobs when its latest attempt failed only because jobs never started (by
the same rule), that attempt finished at least 30 minutes earlier, and its first attempt was created less than 24
hours earlier, whatever its attempt number. Past 24 hours, the sweep SHALL NOT re-run it, and its summary SHALL
give `gh run rerun <id> -R <repo> --failed`.

#### Scenario: An outage that outlasts the immediate re-runs
- **WHEN** troupe run 51329846292, started at 12:15, has used its 3 attempts by 13:14 and macOS capacity returns at
  00:33 the next day
- **THEN** the sweep re-runs it about once an hour from 14:00, and the first attempt after 00:33 runs the leg, with
  no hand re-run

#### Scenario: An attempt that has only just finished
- **WHEN** attempt 3 finished 10 minutes before the sweep runs
- **THEN** the sweep leaves it to its next run

#### Scenario: A run the completion judge missed
- **WHEN** attempt 1 of a run failed only because a leg never started an hour ago, and the completion judge couldn't
  read it
- **THEN** the sweep re-runs it

#### Scenario: Past 24 hours
- **WHEN** a run whose first attempt was created 25 hours ago still fails only because a leg never started
- **THEN** the sweep doesn't re-run it, and its summary gives `gh run rerun <id> -R <repo> --failed`

#### Scenario: A real failure on a later attempt
- **WHEN** attempt 4 of a run got its macOS runner and a test failed
- **THEN** the sweep doesn't re-run it

#### Scenario: A merge-queue run
- **WHEN** a `merge_group` run failed only because a leg never started
- **THEN** the sweep doesn't re-run it, since auto-merge re-queues its pull request

### Requirement: The sweep re-runs only a run that still tests something
The sweep SHALL re-run a run only while it's the newest of its workflow on its branch and event. A pull request's run
SHALL be re-run only while that pull request is open and its head is the run's head.

#### Scenario: A pull request that has moved on
- **WHEN** a pull request's run lost its macOS leg, and the pull request has since been pushed to, merged or closed
- **THEN** the sweep doesn't re-run it

#### Scenario: A newer run on main
- **WHEN** main's CI run lost a leg, and a newer push to main has its own run
- **THEN** the sweep doesn't re-run the older one

### Requirement: The sweep re-runs Dependabot's runs on the same pace
The sweep SHALL judge and re-run a run Dependabot started, or re-ran, as it does any other, from its first attempt, at
most once an hour and for 24 hours. The sweep SHALL read only GitHub's API, SHALL check out no pull request's code,
and SHALL run no step a pull request can change.

#### Scenario: A Dependabot pull request's macOS leg
- **WHEN** a Dependabot pull request's CI run, attempt 1, fails at 10:00 only because a leg never started
- **THEN** the completion judge skips it, and the sweep re-runs it after 10:30, as `github-actions[bot]`

#### Scenario: What the sweep runs
- **WHEN** the sweep runs
- **THEN** it checks out only the default branch's copy of the script, and reads only run ids and attempts from
  GitHub

## MODIFIED Requirements

### Requirement: A run whose only failures never started is re-run
When a workflow run completes in a governed repository, its failed jobs SHALL be re-run automatically when at least
one job in that attempt never started, and every other job that didn't pass or skip is a check that named those jobs
as runner capacity. This SHALL hold for every workflow, OS and event, except `merge_group`, and the re-running
workflow itself. A run with any other failure SHALL NOT be re-run. The summary SHALL say what was decided and why.

#### Scenario: A pull request's run with one never-started leg
- **WHEN** a pull request's CI run, attempt 1, fails only because one leg never started
- **THEN** its failed jobs are re-run as attempt 2, and the summary says "no runner (GitHub capacity): re-ran 1 job,
  attempt 2 of 3"

#### Scenario: An aggregate that failed because of the leg
- **WHEN** a run's only failures are a never-started leg and `guard tests`, whose output named that leg as "no
  runner (GitHub capacity), not a test failure"
- **THEN** it's re-run

#### Scenario: An aggregate that doesn't say why it failed
- **WHEN** a run's only failures are a never-started leg and an aggregate whose output doesn't name it as capacity
- **THEN** it isn't re-run, since nothing shows the aggregate failed only because of the leg

#### Scenario: A real failure beside a never-started leg
- **WHEN** a run has one leg that never started and one whose tests failed
- **THEN** it isn't re-run, and the summary names the failed leg as the reason

#### Scenario: Another workflow
- **WHEN** a run of `guard`, `claude review` or any other workflow fails only because a job never started
- **THEN** it's re-run under the same conditions

#### Scenario: A run Dependabot started
- **WHEN** a Dependabot pull request's CI run fails only because a leg never started
- **THEN** the completion judge doesn't judge it, since GitHub gives it a read-only token for one, and the hourly
  sweep re-runs it

#### Scenario: The re-running workflow's own run
- **WHEN** the re-running workflow's own run completes
- **THEN** it doesn't judge or re-run itself

### Requirement: A check that judges other jobs names a never-started job as capacity
A check that passes or fails on other jobs' results SHALL name each of those jobs that never started as "no runner
(GitHub capacity), not a test failure", with what happens next: an immediate re-run and its attempt, the hourly
re-runs and when they end, the command to re-run by hand once they have, or, in a merge group, that auto-merge
re-queues it. The check SHALL still fail. A job that failed for any other reason SHALL be reported as before.

#### Scenario: `guard tests` after a macOS leg never started
- **WHEN** one of the guard's test legs never started in a pull request's run, attempt 1
- **THEN** `guard tests` fails, and its output names that leg as "no runner (GitHub capacity), not a test failure"
  and says it's re-run automatically (attempt 2 of 3)

#### Scenario: `guard tests` on the third attempt
- **WHEN** a guard test leg never started on attempt 3 of a run created at 12:15
- **THEN** `guard tests` names it as capacity and says it's re-run hourly until 12:15 the next day, then by hand
  with `gh run rerun <id> -R <repo> --failed`

#### Scenario: `guard tests` past 24 hours
- **WHEN** a guard test leg never started on an attempt more than 24 hours after the run was created
- **THEN** `guard tests` names it as capacity and gives `gh run rerun <id> -R <repo> --failed`

#### Scenario: `claude review completed` after a session never started
- **WHEN** a review session job never started
- **THEN** `claude review completed` fails, naming that job as runner capacity

#### Scenario: A leg that failed its tests
- **WHEN** a guard test leg ran and failed
- **THEN** `guard tests` doesn't mention capacity

#### Scenario: A leg in a merge group
- **WHEN** a guard test leg never started in a merge-queue run for #608
- **THEN** `guard tests` names it as capacity and says the merge queue drops the entry and auto-merge re-queues #608,
  giving `gh pr merge 608 -R troupe-run/troupe --auto --rebase` for when it doesn't

## REMOVED Requirements

### Requirement: A run is re-run at most to its third attempt, and only while it's the newest
**Reason**: Three back-to-back attempts are used up within an hour, and a capacity outage lasts longer (#655).
**Migration**: "A run is re-run at once up to its third attempt, while it's the newest" keeps the immediate re-runs
and the newest-run rule. "A run that lost a job to capacity is re-run hourly for 24 hours" replaces the hand re-run at
attempt 3, which now comes only after 24 hours.
