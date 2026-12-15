## ADDED Requirements

### Requirement: The OpenSpec pin is checked against npm weekly
A check in troupe-run/infrastructure SHALL compare the OpenSpec version `.github/workflows/guard.yml` pins
(`OPENSPEC_VERSION`) with the version npm's registry gives as `latest` for `@fission-ai/openspec`. It SHALL run every
week on a schedule and by hand, from `main`, and SHALL NOT run on pull requests. It SHALL NOT change the pin.

#### Scenario: A newer release is published
- **WHEN** `guard.yml` pins `2.4.1` and npm's `latest` is `2.5.0`
- **THEN** the next weekly run finds the pin behind, and `guard.yml` is unchanged

#### Scenario: The pin is current
- **WHEN** `guard.yml` pins `2.4.1` and npm's `latest` is `2.4.1`
- **THEN** the run finds the pin current

### Requirement: A pin behind npm keeps one tracking issue
The check SHALL keep one issue in troupe-run/infrastructure, titled "OpenSpec pin is behind", labelled
`dependencies` and opened by the workflow's own token. It SHALL open the issue when `latest` is newer than the pin and
none is open, replace its body when either version differs from the body's, and close it with a comment when the pin
is at or past `latest`. A pin behind SHALL NOT fail the run.

#### Scenario: The pin falls behind
- **WHEN** the pin is `2.4.1`, `latest` is `2.5.0` and no such issue is open
- **THEN** the run opens "OpenSpec pin is behind", naming both versions, and succeeds

#### Scenario: Another release while the issue is open
- **WHEN** the issue names `2.5.0` and `latest` is now `2.6.0`
- **THEN** the run replaces the body to name `2.6.0`, and opens no second issue

#### Scenario: The pin catches up
- **WHEN** the issue is open and the pin is now `latest`
- **THEN** the run closes the issue with a comment naming the version

### Requirement: The issue says how to move the pin
The tracking issue's body SHALL name the pinned version and `latest`, link the OpenSpec releases page, and point to
"Moving the OpenSpec version" in `docs/tool-versions.md`. It SHALL say to run `openspec update` at `latest` in
each governed repository and read the whole diff first, then validate each repository's `main`, before the pin moves.

#### Scenario: Reading the issue
- **WHEN** the issue is opened for pin `2.4.1` and `latest` `2.5.0`
- **THEN** its body names both, links the releases, and names the procedure to follow
- **AND** it says to work out each repository's `openspec update` diff at `2.5.0` before moving the pin

### Requirement: A newly opened issue goes on the board
When the check opens the tracking issue, a separate job SHALL add it to the troupe roadmap board (project 1) with the
board App's token from infrastructure's `board` environment, after checking that what it was handed is an issue URL
in troupe-run/infrastructure. Only that job SHALL be able to read the App's key.

#### Scenario: An issue is opened
- **WHEN** a run opens the tracking issue
- **THEN** the board job adds it to the troupe roadmap board

#### Scenario: Nothing is opened
- **WHEN** a run edits, closes or leaves the issue
- **THEN** the board job doesn't run

### Requirement: What can't be read fails the run
When `guard.yml` doesn't set `OPENSPEC_VERSION` exactly once to an exact version, or npm's answer can't be read or
isn't an exact version, the run SHALL fail, naming what it couldn't read and why, and SHALL leave the tracking issue as
it is.

#### Scenario: The registry can't be reached
- **WHEN** the request to npm's registry fails
- **THEN** the run fails naming the registry and the error, and opens, edits and closes nothing

#### Scenario: The pin is a range
- **WHEN** `guard.yml` sets `OPENSPEC_VERSION: ^2.4.1`
- **THEN** the run fails naming `guard.yml` and the value, and touches no issue

### Requirement: Run elsewhere, the check only reads
Run anywhere but GitHub Actions, the check SHALL read the pin, npm's `latest` and the open issue, print what it would
do, and SHALL NOT open, edit or close any issue.

#### Scenario: Run locally
- **WHEN** a person runs the check on their machine and the pin is behind
- **THEN** it prints that it would open the issue, and opens nothing
