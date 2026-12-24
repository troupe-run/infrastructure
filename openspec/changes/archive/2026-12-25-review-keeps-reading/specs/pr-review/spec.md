## MODIFIED Requirements

### Requirement: Source and test files are split into parts, each read by its own session
Before any session starts, a review run SHALL split the changed source and test files into parts of at most a declared
number of Reads, keeping each file's targets in one part and files of one folder together, up to a declared number of
parts. Each part SHALL be reviewed by its own session. The first session, the lead, SHALL also carry the prose and the
whole-pull-request checks. A pull request whose source and test files fit in one part SHALL get one session.

#### Scenario: A small pull request
- **WHEN** a pull request changes three Python files and a Markdown file, needing 8 Reads
- **THEN** one session reviews it, reading the three files and the Markdown file, and doing every check

#### Scenario: A runner pull request
- **WHEN** a pull request's source and test files need three times the declared Reads per part
- **THEN** four sessions run: the lead with the prose and the checks, and three parts that together hold every source
  and test file once

#### Scenario: More than the parts allow
- **WHEN** a pull request's source and test files need more Reads than the declared parts times the Reads per part
- **THEN** the lead and the declared number of parts run, each part larger than the declared Reads, and no file is
  left off

#### Scenario: A lead that gives up its code, as on troupe#908
- **WHEN** a pull request's 192 source and test files need more Reads than one part holds, and it changes 66 prose
  files
- **THEN** the lead's list holds the 66 prose files and no source or test file, and three parts hold the 192

#### Scenario: Nothing but prose and data
- **WHEN** a pull request changes only Markdown, files under `openspec/` and fixtures
- **THEN** one session reviews it, with the prose to read and no source or test file

#### Scenario: A newer push
- **WHEN** a member pushes while a review's parts are running
- **THEN** every session of the earlier review that shares a part number with the new review is cancelled

### Requirement: A coverage failure names the owner's route past it
When `claude review completed` fails for what the review read, its message SHALL name the re-run first, saying that
the re-run reads only the source and test files still unread. It SHALL then name the owner's route: reviewing the pull
request by hand and merging it with `gh pr merge <n> -R <repository> --rebase --admin`. It SHALL fill in the pull
request's number and repository only from valid values, and SHALL say auto-merge stays blocked on the failed check
until then.

#### Scenario: infrastructure#602's coverage failure
- **WHEN** the review of infrastructure#602's head left source files unread, and the check fails
- **THEN** its message names `gh run rerun <id>` with the run's ID, says the re-run reads only what's still unread,
  and names `gh pr merge 602 -R troupe-run/infrastructure --rebase --admin` as the owner's route after reviewing by
  hand, saying auto-merge stays blocked until then

#### Scenario: Coverage that couldn't be measured
- **WHEN** the check fails because coverage is unknown
- **THEN** its message names the same route

#### Scenario: The pull request's number or repository can't be read
- **WHEN** the check fails for coverage and the run's pull request number or repository is missing or malformed
- **THEN** the message names the command with `<n>` or `troupe-run/<repo>` in its place, never a guessed value

#### Scenario: A review that didn't complete
- **WHEN** the check fails because a job of the review didn't complete
- **THEN** its message names the re-run only, not the owner's route
