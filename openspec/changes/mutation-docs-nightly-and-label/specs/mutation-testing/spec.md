# Spec Delta

## MODIFIED Requirements

### Requirement: Mutation testing's settings are declared once
The score threshold, the ratchet's tolerance, the time budgets, how many mutants run at once, the fewest mutants a
module needs to be judged, the most new issues one run may open per repository, the tool versions, and what each
repository mutates and tests SHALL be declared in one file in infrastructure. Every job SHALL read them from there. An
unknown or malformed setting SHALL fail the check.

#### Scenario: The threshold moves
- **WHEN** a pull request changes the threshold in the settings file
- **THEN** the next run judges every module by the new threshold, and nothing else needs to change

#### Scenario: A misspelt setting
- **WHEN** the settings file has a key it doesn't declare, or a threshold outside 0 to 100
- **THEN** `scripts/check.py` fails, naming the file, the key and what's valid

#### Scenario: The job timeout follows the budget
- **WHEN** the budget changes and the workflow's job timeout doesn't
- **THEN** this repository's tests fail, naming both

#### Scenario: Fewer mutants at once
- **WHEN** the settings say 2 mutants run at once
- **THEN** the scheduled run and the pull request report each run mutmut with at most 2 children

### Requirement: New survivors are attributed to the pull request that added them
The scheduled run SHALL call a surviving mutant new when the line it mutates was last changed by a commit that isn't
in the previous successful scheduled run's tested commit for that repository, a dispatch included. The module's issue
SHALL list new survivors first, each naming the commit and the merged pull request that contains it, so GitHub
cross-references the issue on that pull request. With no previous run to compare with, no survivor SHALL be called
new.

#### Scenario: A pull request adds an untested branch
- **WHEN** a pull request merged since the previous scheduled run adds a line whose mutant survives
- **THEN** the module's issue lists that survivor under new survivors, naming the pull request, and the pull request's
  timeline shows the issue mentioning it

#### Scenario: An old survivor
- **WHEN** a survivor's line was last changed before the previous successful scheduled run's tested commit
- **THEN** it's listed with the other survivors, with no pull request named

#### Scenario: The first run
- **WHEN** no previous successful scheduled run's report is available
- **THEN** no survivor is called new

### Requirement: The repositories that get coverage and mutation testing are named in one place
One list in troupe-run/infrastructure SHALL name the repositories that get coverage and mutation testing: the scheduled
mutation run, the pull request mutation report, and a coverage gate. The scheduled run's jobs, and which repositories
receive the pull request report, SHALL follow it and nothing else. Infrastructure's own check SHALL measure coverage
only when the list names infrastructure. Adding a repository SHALL take one pull request to the list.

#### Scenario: The list today
- **WHEN** the list names only troupe
- **THEN** the scheduled run mutates troupe alone, only troupe receives the pull request report, and infrastructure's
  own check measures no coverage

#### Scenario: A repository is taken off the list
- **WHEN** a pull request removes website from the list, and website held the delivered pull request report
- **THEN** the plan deletes the report's workflow and scripts from website, and website's delivered file list no
  longer names them

#### Scenario: Infrastructure's coverage follows the list
- **WHEN** infrastructure's `quality-gates.toml` declares `[coverage]` while the list doesn't name infrastructure
- **THEN** this repository's tests fail, naming the table and the list

### Requirement: A mutation run records the resources it uses
While a scheduled or pull request mutation run mutates, its job SHALL record the runner's memory, swap, disk and load at
least once a minute, both in the job's log and in a file uploaded with the run's report, so a run whose runner is lost
still leaves what it last recorded.

#### Scenario: The runner is lost
- **WHEN** the runner stops responding while mutmut runs
- **THEN** the job's log, as far as it was kept, shows the readings up to then, each with its time

#### Scenario: The run finishes
- **WHEN** a run finishes
- **THEN** its uploaded report includes the readings file, and the run's summary gives the lowest free memory seen

### Requirement: A run's report names its crashed mutants
A mutation run's report SHALL record each crashed mutant as it records a survivor: its name, path, line and change,
and the tool's exit code where it gives one. The scheduled run's summary SHALL list them with what each ended, so the
owner can decide on exclusions from them. No mutant SHALL be excluded without the owner.

#### Scenario: A mutant crashes its tests
- **WHEN** a mutant's tests die by a signal and mutmut records the mutant as crashed
- **THEN** the report lists it with its name, path, line, change and exit code, and the summary lists it as having
  ended only its own test process

#### Scenario: A crash that ends the run
- **WHEN** a mutant ends the unit's mutmut itself
- **THEN** the report has no entry for it, and the step says the run was killed or exited, as it does for any run
  that ends early

#### Scenario: A malformed list
- **WHEN** a report's module counts 2 crashed and lists 1 crashed mutant
- **THEN** reading the report fails, naming the module and both numbers

### Requirement: A runaway mutant ends only its own tests
When the settings give a per-mutant memory cap, each process that tests a mutant SHALL run under it, so a mutant whose
tests allocate past it ends only those tests, and the run records it and goes on. The passes with no mutant SHALL run
without it. A cap that isn't null or a whole number in range SHALL be refused, naming the setting. The cap SHALL be
set from a recorded run's measured peaks, never by arithmetic on the cgroup's limit.

#### Scenario: A mutant allocates without bound
- **WHEN** a mutant makes its tests allocate memory past the cap
- **THEN** only that mutant's test process fails, the mutant is counted as killed or crashed (and named if crashed),
  and the run carries on to the next mutant

#### Scenario: The passes with no mutant
- **WHEN** mutmut runs its stats and clean passes
- **THEN** they run without the cap, as before

#### Scenario: No cap
- **WHEN** the setting is null
- **THEN** no mutant's process is capped, and the run behaves as before

#### Scenario: A malformed cap
- **WHEN** the setting is a string, a fraction, or out of range
- **THEN** reading the settings fails, naming the setting, its value and the range

#### Scenario: The cap troupe runs under
- **WHEN** troupe's scheduled run reads the settings
- **THEN** each mutant's process is capped at 2,048 MB, set from dry run 44693481824's peaks (mutmut's own 1,111 MB
  and the largest ordinary mutant's 1,270 MB of virtual size, plus half, rounded up to 256 MB)

### Requirement: A survivor that can't be attributed is named, and the report stands
When the commit that last changed a survivor's line can't be found, the run SHALL report that survivor with no commit
and not new, log why, and write the report. The scheduled run's summary SHALL name each such survivor as unattributed.

#### Scenario: A blame fails
- **WHEN** `git blame` fails for one survivor's line
- **THEN** the report is written with every module's results, that survivor has no commit, and the summary names it
  as unattributed

#### Scenario: Every blame succeeds
- **WHEN** every survivor's line can be blamed
- **THEN** the summary has no unattributed section
