# runner-capacity Specification

## Purpose

How a CI job that never got a runner is told apart from a job that ran and failed, re-run without anyone acting, and
reported as GitHub's capacity rather than as a test failure, in every workflow of every governed repository.

## Requirements

### Requirement: A job never started only when GitHub says it couldn't get a runner
A job SHALL count as never-started when, and only when, its conclusion is `cancelled`, it has no runner (`runner_id`
0 or absent), it ran no steps, and its check run carries GitHub's annotation saying the job "was not acquired by
Runner". Any other job SHALL NOT count, whatever else it shares with one, and nor SHALL a job whose annotations can't
be read. The rule SHALL be the same for every OS.

#### Scenario: A macOS leg that never got a runner
- **WHEN** a job is cancelled with no runner and no steps, and its check run's annotations include "The job was not
  acquired by Runner of type hosted even after multiple attempts" (infrastructure run 46762302993)
- **THEN** it counts as never-started

#### Scenario: A job cancelled by a newer push
- **WHEN** a job is cancelled with no runner and no steps, and its only annotation is "Canceling since a higher
  priority waiting request for ... exists"
- **THEN** it doesn't count as never-started

#### Scenario: A run cancelled before its matrix expanded
- **WHEN** a job is cancelled with no runner, no steps and no annotations
- **THEN** it doesn't count as never-started

#### Scenario: Annotations that can't be read
- **WHEN** reading a cancelled, runnerless job's annotations fails
- **THEN** it doesn't count as never-started, and the output says the annotations couldn't be read

#### Scenario: A job on any OS
- **WHEN** a Linux or Windows job meets all four conditions
- **THEN** it counts as never-started, as a macOS job would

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

### Requirement: A merge-queue entry dropped for runner capacity is reported on its pull request
A `merge_group` run SHALL NOT be re-run. When every job in it that didn't pass or skip never started, the pull request
it tested SHALL get one comment saying it was dropped for runner capacity, not a test failure, that auto-merge
re-queues it automatically up to its cap (spec: auto-merge), and the command to re-queue it by hand if auto-merge says
it didn't: `gh pr merge <n> -R <repo> --auto --rebase`.

#### Scenario: A queue run that lost a leg to capacity
- **WHEN** troupe's merge-queue run for #608 fails only because its macOS leg never started
- **THEN** it isn't re-run, and #608 gets a comment "Dropped from the merge queue for runner capacity, not a test
  failure", naming the leg, saying auto-merge re-queues it, and giving
  `gh pr merge 608 -R troupe-run/troupe --auto --rebase` for when auto-merge says it didn't

#### Scenario: A queue run with a real failure
- **WHEN** a merge-queue run fails because a test failed
- **THEN** no comment is posted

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

### Requirement: A run that can't have a never-started job starts no judge
The re-running workflow SHALL skip an auto-merge run and a run whose conclusion is `startup_failure`, as it skips its
own runs, deciding from the completed run's event before any job starts. A run cancelled while it waited in its concurrency
group has no jobs, and nor does a run that failed at startup. An auto-merge run that lost its job to capacity is
judged again by the next auto-merge run, which judges every open pull request.

#### Scenario: auto-merge replaced in its queue
- **WHEN** an auto-merge run is cancelled because a newer auto-merge run replaced it
- **THEN** the re-running workflow's job is skipped, and takes no runner

#### Scenario: A run that failed at startup
- **WHEN** a dependabot-dispatch run concludes `startup_failure`
- **THEN** the re-running workflow's job is skipped, and takes no runner

#### Scenario: A cancelled CI run
- **WHEN** a pull request's CI run is cancelled
- **THEN** the re-running workflow's job starts and judges it, as before

### Requirement: A check that judges other jobs knows GitHub's `abandoned` result
A check that passes or fails on another job's result SHALL treat `abandoned` as GitHub's result for jobs one of which
never got a runner. It SHALL fail, say what `abandoned` means, and point at the jobs it named as "no runner (GitHub
capacity)" and at what happens next, as it does for `cancelled`. The run SHALL be re-run, or its pull request
re-queued, as one whose result was `cancelled`.

#### Scenario: troupe#889's merge-queue run
- **WHEN** `check (macos-latest, Python 3.15)` never got a runner in merge-queue run 50935861235, and GitHub gave
  `check` the legs' result `abandoned`
- **THEN** `check` fails, naming the leg as "no runner (GitHub capacity), not a test failure", and saying `abandoned`
  is GitHub's result when a leg never got a runner, not that the value is unknown
- **AND** the pull request is re-queued for no runner

#### Scenario: `guard tests` with abandoned legs
- **WHEN** the guard's test legs' result is `abandoned`
- **THEN** `guard tests` fails, saying what `abandoned` means and pointing at the legs named above as having no runner

#### Scenario: `delivery preview` with abandoned previews
- **WHEN** the delivery previews' result is `abandoned`
- **THEN** `delivery preview` fails, saying what `abandoned` means and pointing at the previews named above as having
  no runner

#### Scenario: `claude review completed` after an abandoned review job
- **WHEN** a review job's result is `abandoned`
- **THEN** `claude review completed` names the jobs that never got a runner, and says what `abandoned` means beside
  that job

### Requirement: A check refuses a result GitHub isn't known to report
A check that passes or fails on another job's result SHALL fail on a result other than `success`, `failure`,
`cancelled`, `skipped` and `abandoned`. It SHALL name the value and the results it knows. The list and the wording
SHALL be defined once, beside the rule for a job that never started, and every such check SHALL use them.

#### Scenario: A result nobody has seen
- **WHEN** the guard's test legs' result is `timed_out`
- **THEN** `guard tests` fails, saying `timed_out` isn't a result GitHub is known to report and listing the five it
  knows

#### Scenario: No result at all
- **WHEN** the delivery previews' result is empty
- **THEN** `delivery preview` fails, saying it was given no result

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
A sweep SHALL re-run a run's failed jobs when its latest attempt failed only because jobs never started (by the same
rule), that attempt finished at least 30 minutes earlier, and its first attempt was created less than 24 hours
earlier, whatever its attempt number. Past 24 hours, the sweep SHALL NOT re-run it, and its summary SHALL give
`gh run rerun <id> -R <repo> --failed`.

#### Scenario: An outage that outlasts the immediate re-runs
- **WHEN** troupe run 51329846292, started at 12:15, has used its 3 attempts by 13:14 and macOS capacity returns at
  00:33 the next day
- **THEN** the sweep re-runs it at least once an hour from 14:00 while the repository has runs that don't pass, and
  the first attempt after 00:33 runs the leg, with no hand re-run

#### Scenario: An attempt that has only just finished
- **WHEN** attempt 3 finished 10 minutes before the sweep runs
- **THEN** the sweep leaves it to a later sweep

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

### Requirement: The sweep runs after each completion the judge takes, and hourly
The sweep SHALL run in the completion judge's job, after the judge and on the same runner, whenever that job starts,
whatever the judge decided. It SHALL also run on an hourly schedule, as the net for a repository with no completion
to judge. No other event SHALL start it, and it SHALL ask for no runner of its own on a completion.

#### Scenario: A busy repository during an outage
- **WHEN** troupe's CI runs fail or are cancelled every 20 minutes while macOS has no capacity, and the hourly
  schedule doesn't fire for 5 hours
- **THEN** a sweep runs after each of those completions, and a run that lost its leg is re-run each time it has
  rested 30 minutes

#### Scenario: A quiet repository
- **WHEN** no run in claude-plugins finishes for 6 hours after one lost a leg to capacity
- **THEN** only the hourly schedule sweeps, whenever GitHub starts it

#### Scenario: The judge fails
- **WHEN** the judge step fails reading the run it was started for
- **THEN** the sweep step still runs, and the job fails

#### Scenario: A run that passes
- **WHEN** a run concludes `success`
- **THEN** no judge job starts, so no sweep runs for it

### Requirement: A run already re-running isn't a failed re-run
When the sweep asks to re-run a run and GitHub answers that the run is already running, the sweep SHALL record it in
its summary as already re-running and SHALL NOT count it as a failed re-run.

#### Scenario: Two sweeps at once
- **WHEN** two completions in troupe start two sweeps a few seconds apart, and both find the same run due
- **THEN** one re-runs it, the other's summary says it's already re-running, and neither job fails for it

#### Scenario: Any other refusal
- **WHEN** GitHub refuses a re-run for any other reason
- **THEN** the sweep counts it as failed and exits 1, after judging the rest
