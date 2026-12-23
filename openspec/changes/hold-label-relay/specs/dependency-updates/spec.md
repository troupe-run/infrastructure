## ADDED Requirements

### Requirement: A hold label change reaches the dispatcher through an unprivileged run
Each repository that receives the guard SHALL hold the delivered "hold label" workflow. It SHALL run on a pull
request's label changes, with no permissions, secrets or environment, and its job SHALL run only when the label is
`hold`. The dispatcher SHALL learn of a `hold` change from that run's completion, not from the label event itself.

#### Scenario: The owner adds hold in website
- **WHEN** the owner adds `hold` to a website pull request
- **THEN** website's "hold label" run succeeds, and its completion starts the dispatcher, which starts
  `auto-merge.yml` on infrastructure's `main`

#### Scenario: Dependabot labels its pull request in troupe
- **WHEN** Dependabot adds `dependencies` to a troupe pull request
- **THEN** the "hold label" run's job is skipped, and so are both of the dispatcher's jobs for its completion

### Requirement: The dispatcher never triggers on pull_request_target
The dispatcher SHALL NOT trigger on `pull_request_target`, which GitHub blocks on a public repository that has no
Actions event policy allowing it. No run of the dispatcher SHALL fail at startup for that reason.

#### Scenario: A label change in claude-plugins
- **WHEN** any label is added to or removed from a claude-plugins pull request
- **THEN** no dispatcher run concludes `startup_failure`
