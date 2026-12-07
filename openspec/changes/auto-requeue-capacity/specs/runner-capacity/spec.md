# Spec Delta

## MODIFIED Requirements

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
(GitHub capacity), not a test failure", with what happens next: an automatic re-run and its attempt, the command to
re-run by hand once the attempts are used up, or, in a merge group, that auto-merge re-queues it. The check SHALL
still fail. A job that failed for any other reason SHALL be reported as before.

#### Scenario: `guard tests` after a macOS leg never started
- **WHEN** one of the guard's test legs never started in a pull request's run, attempt 1
- **THEN** `guard tests` fails, and its output names that leg as "no runner (GitHub capacity), not a test failure"
  and says it's re-run automatically (attempt 2 of 3)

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
