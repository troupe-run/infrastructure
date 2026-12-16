# Spec Delta

## ADDED Requirements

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
