## ADDED Requirements

### Requirement: A hold label change in infrastructure reaches the evaluator through an unprivileged run
In infrastructure, `auto-merge.yml` SHALL learn of a `hold` label change from the "hold label" workflow's completed
run, as the dispatcher does in the other repositories, and SHALL NOT trigger on `pull_request_target`. A `hold`
change's run SHALL start the evaluator, and another label's skipped run SHALL NOT.

#### Scenario: The owner adds hold in infrastructure
- **WHEN** the owner adds `hold` to an infrastructure pull request the App queued
- **THEN** the "hold label" run succeeds, its completion starts the evaluator, and the pull request is taken out of
  the queue

#### Scenario: The App adds auto-merged in infrastructure
- **WHEN** the App adds `auto-merged` to an infrastructure pull request
- **THEN** the "hold label" run's job is skipped, and the evaluator doesn't run for its completion
