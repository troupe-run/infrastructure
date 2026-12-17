# Spec Delta

## ADDED Requirements

### Requirement: A coverage failure names the owner's route past it
When `claude review completed` fails for what the review read, its message SHALL name, besides the re-run, the owner's
route: reviewing the pull request by hand and merging it with `gh pr merge <n> -R <repository> --rebase --admin`. It
SHALL fill in the pull request's number and repository only from valid values, and SHALL say auto-merge stays blocked
on the failed check until then.

#### Scenario: infrastructure#602's coverage failure
- **WHEN** the review of infrastructure#602's head left source files unread, and the check fails
- **THEN** its message names `gh run rerun <id>` with the run's ID, and
  `gh pr merge 602 -R troupe-run/infrastructure --rebase --admin` as the owner's route after reviewing by hand, saying
  auto-merge stays blocked until then

#### Scenario: Coverage that couldn't be measured
- **WHEN** the check fails because coverage is unknown
- **THEN** its message names the same route

#### Scenario: The pull request's number or repository can't be read
- **WHEN** the check fails for coverage and the run's pull request number or repository is missing or malformed
- **THEN** the message names the command with `<n>` or `troupe-run/<repo>` in its place, never a guessed value

#### Scenario: A review that didn't complete
- **WHEN** the check fails because a job of the review didn't complete
- **THEN** its message names the re-run only, not the owner's route
