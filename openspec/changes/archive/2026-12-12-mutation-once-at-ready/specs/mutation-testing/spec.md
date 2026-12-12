## MODIFIED Requirements

### Requirement: Each ready pull request's changed code is mutation tested, as a report
On each pull request in each repository the list names that receives the guard's files, a workflow delivered from
infrastructure SHALL mutate the code the pull request changed once, when it's ready for review, and report the
surviving mutants on changed lines in one comment on the pull request and in the run's summary, with its runtime. It
SHALL NOT be a required check, and SHALL conclude success when it finds survivors. Only its own failure to run SHALL
fail it.

#### Scenario: A repository the list doesn't name
- **WHEN** a ready pull request in infrastructure, which holds the report's workflow as its source but isn't on the
  list, is tested
- **THEN** the report mutates nothing and runs no tests, says the repository isn't on the list, and doesn't fail

#### Scenario: A branch made before a delivery
- **WHEN** a ready pull request's branch was made before infrastructure delivered the report's scripts to its
  repository
- **THEN** the report runs on the pull request's merge with its base, which has them, and mutates only the lines the
  pull request changed

#### Scenario: A pull request leaves a changed line untested
- **WHEN** a ready pull request changes a function, and a mutant on a changed line survives
- **THEN** the pull request's mutation comment lists it with its location and change, the job succeeds, and the merge
  isn't held

#### Scenario: An exempted line
- **WHEN** a changed line carries the tool's exemption with a reason
- **THEN** no mutant on it is reported

#### Scenario: Unchanged code isn't reported
- **WHEN** a mutant survives on a line the pull request didn't change
- **THEN** it isn't in the comment

#### Scenario: Marked ready
- **WHEN** a draft pull request is marked ready for review
- **THEN** its changes are mutated, and the comment is written, or edited in place if one exists, so no second
  comment appears

#### Scenario: Opened ready
- **WHEN** a pull request is opened, not as a draft
- **THEN** its changes are mutated

#### Scenario: Another push
- **WHEN** a ready pull request is pushed to, or closed and reopened
- **THEN** nothing is mutated and no tests run

#### Scenario: A push while the run mutates
- **WHEN** a pull request is pushed to while its run is mutating
- **THEN** that run isn't cancelled: it finishes and writes its report

#### Scenario: A draft
- **WHEN** a draft pull request is opened or pushed to
- **THEN** no mutation runs

#### Scenario: No source changed
- **WHEN** a ready pull request changes no file the repository's targets mutate
- **THEN** nothing is mutated, and the comment, if one exists, says so

#### Scenario: The runtime is recorded
- **WHEN** the run finishes, or stops at its budget
- **THEN** its comment and its report give the time of each step and of the whole job

## ADDED Requirements

### Requirement: A pull request's mutation report names the head it measured
The pull request's mutation comment and the run's summary SHALL name the pull request's head commit the run mutated.
The report the mutating job hands on SHALL carry that commit, and the comment job SHALL refuse a report whose commit
isn't a full commit hash.

#### Scenario: The report is written
- **WHEN** a run mutates a ready pull request whose head is `abc1234…`
- **THEN** its comment and its summary say the report measured `abc1234`

#### Scenario: A malformed head
- **WHEN** the comment job reads a report whose head isn't 40 hexadecimal characters
- **THEN** it writes no comment and fails, naming the head

### Requirement: A mutation report a later push overtook says so
Once a pull request's head isn't the head its mutation comment measured, the comment SHALL say so: the head it
measured, the head now, that later pushes weren't mutated, and how to ask for a fresh run. The run on each later push
SHALL say the push wasn't mutated in its summary. The notice SHALL go once the head is the measured one again.

#### Scenario: A push after the report
- **WHEN** a pull request whose comment measured `abc1234` is pushed to, and its head becomes `def5678`
- **THEN** the comment says it measured `abc1234`, the head is now `def5678`, later pushes weren't mutated, and the
  `mutate` label asks for a fresh run, and the push's run summary says the push wasn't mutated

#### Scenario: A push during the run
- **WHEN** a pull request is pushed to while its run mutates, before the comment is written
- **THEN** the comment the run writes already says the head has moved on

#### Scenario: Another push
- **WHEN** a pull request whose comment already says it's not current is pushed to again
- **THEN** the same notice names the new head, and no second notice or comment appears

#### Scenario: A new report while a push marks the old one
- **WHEN** a run writes a new report while a push's run is marking the old one
- **THEN** the new report stays on the pull request, marked only if the head has moved on from it

#### Scenario: The head goes back
- **WHEN** the pull request's head is force-pushed back to the commit the comment measured
- **THEN** the notice is taken out

#### Scenario: A comment from before reports named their head
- **WHEN** a pull request whose comment names no head is pushed to
- **THEN** the comment says it doesn't name the head it measured and that pushes since it was written weren't mutated

#### Scenario: No report yet
- **WHEN** a pull request with no mutation comment is pushed to
- **THEN** no comment is written

### Requirement: Marking a report overtaken runs no pull request code
The job that marks a mutation comment as overtaken SHALL mutate nothing and run no tests, SHALL check out only the pull
request's base commit, never its head, and SHALL hold no secret. It SHALL edit only the comment the workflow wrote.

#### Scenario: A push to a pull request with a report
- **WHEN** the job marks a report after a push
- **THEN** it has checked out only the base commit, and edits only the comment the workflow's own account wrote with the
  report's marker

### Requirement: The mutate label asks for a fresh mutation run
Adding the `mutate` label to a ready pull request SHALL mutate its current head as a run at ready does, and the run
SHALL take the label off, so it can be added again. Any other label SHALL start no mutation and cancel no run.

#### Scenario: A fresh run
- **WHEN** someone adds `mutate` to a ready pull request whose comment measured an older head
- **THEN** the label is taken off, the current head is mutated, and the comment is edited to the new report, with no
  notice

#### Scenario: A draft
- **WHEN** someone adds `mutate` to a draft pull request
- **THEN** the label is taken off, nothing is mutated, and a run still mutating carries on

#### Scenario: A closed pull request
- **WHEN** someone adds `mutate` to a merged or closed pull request
- **THEN** the label is taken off and nothing is mutated

#### Scenario: Another label
- **WHEN** another label, such as `auto-merged`, is added while a run mutates
- **THEN** nothing new is mutated, and the run carries on
