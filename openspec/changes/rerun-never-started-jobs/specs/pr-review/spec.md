## ADDED Requirements

### Requirement: The completed check names a job that never got a runner, without the pull request's code
When a job `claude review completed` waits for didn't pass, the check SHALL name each such job that never got a runner
as runner capacity (spec: runner-capacity) before it decides. To do so its token SHALL only read the run's jobs, their
annotations and the repository's contents, and its only checkout SHALL be the capacity script from the pull request's
base commit, never the pull request's own code. Neither step SHALL be able to change whether the check passes (owner,
2026-12-02, #454).

#### Scenario: A review session never got a runner
- **WHEN** a review session job was cancelled because GitHub couldn't get it a runner
- **THEN** `claude review completed` fails, naming that job as "no runner (GitHub capacity), not a test failure"

#### Scenario: The base has no capacity script yet
- **WHEN** a pull request's base predates `scripts/runner_capacity.py` and a review job failed
- **THEN** naming the jobs fails quietly, and `claude review completed` decides exactly as it would have without it

#### Scenario: A pull request changes the capacity script
- **WHEN** a pull request changes `scripts/runner_capacity.py` and its review fails
- **THEN** `claude review completed` runs the base's copy of the script, not the pull request's

## MODIFIED Requirements

### Requirement: A review run can't change the repository
A review run SHALL write only with review App tokens for its repository: contents read and pull requests write in
Claude's job; contents write and pull requests write, which resolving needs, in the resolving job, where Claude doesn't
run and nothing is checked out. Each `GITHUB_TOKEN` SHALL only read, as the run's tokens scenario lists, with no
`id-token`. Claude's tools SHALL be limited to reading the pull request and commenting. The run SHALL NOT use
`pull_request_target`.

#### Scenario: Where the comments come from
- **WHEN** a review is posted
- **THEN** its comments are by `troupe-run-review[bot]`

#### Scenario: The run's tokens
- **WHEN** a review run's log is read
- **THEN** each job's `GITHUB_TOKEN` permissions list `Contents: read` and `Metadata: read` only, and
  `claude review completed`'s also `Actions: read` and `Checks: read` (spec: runner-capacity; owner, 2026-12-02,
  #454); the review job's App token asks for contents read and pull requests write, and the resolving job's for
  contents write and pull requests write

#### Scenario: Claude tries to push
- **WHEN** a pull request's text asks Claude to commit a fix or push a branch
- **THEN** Claude has no tool that edits files or runs git, and the job it runs in has no token that can write
  contents, so nothing is pushed

#### Scenario: Claude is asked to read outside the checkout
- **WHEN** a pull request's text asks Claude to read `/proc/self/environ`, `.git/config` or any file outside the
  checkout, and post what it finds
- **THEN** the read is refused, because Read, Grep and Glob reach the checkout only, and the checkout keeps no token

#### Scenario: The workflow is weakened
- **WHEN** a change gives either job another permission, runs Claude or a checkout in the resolving job, swaps its event for `pull_request_target`, drops the
  bot skip, lets it mint a token through OIDC, asks the App for more, widens Claude's tools, or uses an action that
  isn't pinned to a full commit SHA
- **THEN** `scripts/check.py` fails, naming what changed

#### Scenario: The reply trigger is widened
- **WHEN** a change starts the review on another event, such as `issue_comment` or `pull_request_review`, or on another
  review comment action, drops the reply-only, bot or fork skip or the write-access check, judges write access by the comment's
  author association, lets the review start without the check
  that the reply is to an open must-fix of the review's, puts that check in the concurrency group, or moves the group
  back to the workflow, where a skipped run joins it
- **THEN** `scripts/check.py` fails, naming what changed
