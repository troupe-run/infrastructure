# Spec Delta

## MODIFIED Requirements

### Requirement: The dispatcher starts auto-merge when a pull request changes state
In each repository that receives the guard, the dispatcher SHALL start infrastructure's `auto-merge.yml` on `main`,
with no inputs, for the CI, `guard` and review runs and the label changes that start the evaluator (spec:
auto-merge). In infrastructure it SHALL do nothing for these events, since `auto-merge.yml` runs on them directly.

#### Scenario: CI completes in website
- **WHEN** website's CI completes on a pull request
- **THEN** the dispatcher starts `auto-merge.yml` on infrastructure's `main`, with no inputs

#### Scenario: A hold label is added in troupe
- **WHEN** the owner adds `hold` to a troupe pull request
- **THEN** the dispatcher starts `auto-merge.yml`, which takes the pull request out of the queue if the App queued it

#### Scenario: Dependabot's run
- **WHEN** a "Dependabot Updates" run completes in troupe
- **THEN** the dispatcher starts `dependabot-issues.yml` as before, and not `auto-merge.yml`

#### Scenario: CI completes in claude-plugins
- **WHEN** claude-plugins's CI, the workflow named `CI` whose job is `check`, completes on a pull request
- **THEN** the dispatcher starts `auto-merge.yml` on infrastructure's `main`, with no inputs

## ADDED Requirements

### Requirement: The dispatcher starts no job for an event auto-merge ignores
The dispatcher's auto-merge job SHALL be skipped, before it starts, for a run or label change that doesn't start the
evaluator: a cancelled or skipped run on a pull request or push, a merge-queue run that passed or skipped, and a
label other than `hold`.

#### Scenario: A cancelled guard run in troupe
- **WHEN** troupe's `guard` run on a pull request concludes `cancelled`
- **THEN** the dispatcher's auto-merge job is skipped, and `auto-merge.yml` isn't started

#### Scenario: Dependabot labels its pull request in website
- **WHEN** Dependabot adds `dependencies` to a website pull request
- **THEN** both of the dispatcher's jobs are skipped
