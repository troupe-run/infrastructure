## MODIFIED Requirements

### Requirement: Dependabot's runs start the workflow
Each completed "Dependabot Updates" run in troupe, website or infrastructure SHALL start `dependabot-issues` on
infrastructure's `main`, whatever the run's conclusion or what asked for it. A run SHALL be recognised by its workflow,
not its title. A Dependabot pull request that run opened or rewrote SHALL have its issue and closing line within an
hour of the run completing, with nobody starting the workflow by hand.

#### Scenario: Dependabot opens a pull request in website
- **WHEN** a "Dependabot Updates" run in website opens a pull request and completes
- **THEN** a `dependabot-issues` run starts on infrastructure's `main`, and within the hour the pull request has its
  issue and its closing line

#### Scenario: Dependabot rebases a pull request in troupe
- **WHEN** a "Dependabot Updates" run in troupe rebases a pull request and drops its closing line
- **THEN** a `dependabot-issues` run starts, and within the hour the line is back and `guard` passes
  `pr-closes-issue` again

#### Scenario: A rebase asked for in a comment
- **WHEN** someone comments `@dependabot rebase` or `@dependabot recreate` on a troupe pull request, and the
  "Dependabot Updates" run it starts, titled for that one update, rewrites the description without its closing line
- **THEN** a `dependabot-issues` run starts when that run completes, and the line is back within minutes, not at
  the daily backstop

#### Scenario: Dependabot acts in infrastructure
- **WHEN** a "Dependabot Updates" run in infrastructure completes
- **THEN** a `dependabot-issues` run starts in infrastructure, with no dispatch from another repository

#### Scenario: A burst of Dependabot runs
- **WHEN** several "Dependabot Updates" runs complete within a few minutes, as on Dependabot's weekly run
- **THEN** no two `dependabot-issues` runs are in progress at once, and a run starts after the last of them
  completes
