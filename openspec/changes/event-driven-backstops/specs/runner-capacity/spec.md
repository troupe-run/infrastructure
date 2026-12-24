## MODIFIED Requirements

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

## ADDED Requirements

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
