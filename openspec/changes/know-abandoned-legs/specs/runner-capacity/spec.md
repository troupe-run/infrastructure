# Spec Delta

## ADDED Requirements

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
