## MODIFIED Requirements

### Requirement: The watched workflows are declared in one place
The watched workflows SHALL be declared as data in one file in this repository. Each entry SHALL name the repository,
the workflow file and the age limit in days, and MAY give a minimum of scheduled runs a day. An entry with a missing,
unknown or malformed field SHALL fail the run, naming the entry and the field, and SHALL NOT be skipped.

#### Scenario: website's weekly check is watched
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/website`'s `.github/workflows/links-weekly.yml` with an age limit of 8 days

#### Scenario: website's daily vocabulary drift check is watched
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/website`'s `.github/workflows/vocabulary-daily.yml` with an age limit of 2 days

#### Scenario: The Dependabot issues backstop is watched
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/infrastructure`'s `.github/workflows/dependabot-issues.yml` with an age limit of 2
  days

#### Scenario: The weekly OpenSpec pin check is watched
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/infrastructure`'s `.github/workflows/openspec-pin.yml` with an age limit of 8 days

#### Scenario: Each repository's weekly dependency report is watched
- **WHEN** the declaration is read
- **THEN** it lists `.github/workflows/dependency-report.yml` in each of `troupe-run/infrastructure`,
  `troupe-run/troupe` and `troupe-run/website`, each with an age limit of 8 days

#### Scenario: The daily drift plan is watched
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/infrastructure`'s `.github/workflows/tofu.yml` with an age limit of 2 days

#### Scenario: The sub-daily nets are watched for their rate
- **WHEN** the declaration is read
- **THEN** it lists `troupe-run/infrastructure`'s `auto-merge.yml`, and `rerun-capacity.yml` in each of
  infrastructure, troupe, website and claude-plugins, each with an age limit of 1 day and a minimum of 2 scheduled
  runs a day

#### Scenario: A malformed entry
- **WHEN** an entry's age limit or minimum runs a day is not a positive whole number, or the entry has a field the
  declaration doesn't define
- **THEN** the run fails before reading GitHub, naming the entry and the field, and the tracking issue is untouched

### Requirement: The watch runs daily from infrastructure
The watch SHALL run on a daily schedule in troupe-run/infrastructure, off the top of the hour, and by hand. It SHALL
NOT run on pull requests.

#### Scenario: A day passes
- **WHEN** the daily schedule fires on infrastructure's `main`
- **THEN** the watch reads every declared workflow and updates the tracking issue

#### Scenario: A pull request changes the watch
- **WHEN** a pull request changes the watch's workflow, script or declaration
- **THEN** the watch doesn't run on it, and the repository's tests check the change

#### Scenario: The schedule's minute
- **WHEN** the watch's workflow is read
- **THEN** its cron's minute isn't 0

## ADDED Requirements

### Requirement: A thinned net is a problem
For an entry with a minimum of scheduled runs a day, the watch SHALL also find a problem when fewer runs started by
the schedule than that minimum began in the 24 hours before the watch runs. Runs started any other way SHALL NOT
count. The problem SHALL name the count, the minimum, and that the workflow's events still run it.

#### Scenario: Thinned below the minimum
- **WHEN** `auto-merge.yml` has a minimum of 2 and one scheduled run began in the last 24 hours
- **THEN** the watch reports it as a problem: 1 scheduled run in 24 hours, fewer than 2

#### Scenario: Thinned but alive
- **WHEN** `rerun-capacity.yml` in troupe has a minimum of 2, an hourly cron, and 3 scheduled runs in the last 24
  hours
- **THEN** the watch finds no problem for it

#### Scenario: Busy with events, dead on schedule
- **WHEN** `rerun-capacity.yml` in website ran 40 times on completions and never on its schedule in the last 24 hours
- **THEN** the watch reports it as a problem

#### Scenario: No minimum
- **WHEN** an entry has no minimum, such as `links-weekly.yml`
- **THEN** only its age limit is checked, as before
