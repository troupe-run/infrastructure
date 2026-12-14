## ADDED Requirements

### Requirement: A probe pull request is marked ready at once and never merged
`docs/pull-requests.md` SHALL describe a probe pull request: one that runs diagnostics in a governed
repository's own CI to reproduce a failure a local machine can't. It SHALL say the owner opens it, from a branch with
its own OpenSpec change, with a description that says never to merge and closes no issue; that it's marked ready at
once, its one exception to review-before-ready; and that the agent closes it unmerged and deletes its branch.

#### Scenario: A failure only CI's Windows legs show
- **WHEN** a session needs a test repeated with diagnostics on an OS it can't run locally
- **THEN** the workflow docs name the probe pull request as the route, with troupe-run/troupe#782 as the example

#### Scenario: The probe is marked ready before its review is clean
- **WHEN** an agent marks a probe pull request ready while its review still has findings open
- **THEN** the workflow docs allow it, and the probe's `guard` check still fails on `pr-closes-issue`, so it can't
  merge or qualify for auto-merge

#### Scenario: The run has been read
- **WHEN** the probe's run has been read and what it showed is recorded in the change it serves
- **THEN** the agent closes it unmerged and deletes its branch, and nothing from it lands on `main`

#### Scenario: Any other pull request
- **WHEN** a pull request isn't a probe the owner opened
- **THEN** closing it and deleting its branch stay the owner's
