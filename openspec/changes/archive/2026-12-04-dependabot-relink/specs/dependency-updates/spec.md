## ADDED Requirements

### Requirement: A Dependabot pull request reused for a newer update gets a new issue
When an open Dependabot pull request's issue was closed as completed and the pull request now proposes a different
update than that issue was for, the run SHALL open a new issue for it, as for a new pull request, and add its closing
line. It SHALL comment on each issue naming the other, and SHALL NOT reopen the completed issue. The newest of the
App's issues that name a pull request is its issue.

#### Scenario: Dependabot reuses a pull request after a change took its update over
- **WHEN** a change closes website #172 (Starlight 0.42.11 → 0.43.1) as completed, and Dependabot then rewrites its
  still-open #168 as Starlight 0.43.1 → 0.43.2 with no closing line
- **THEN** the next run opens a new issue in website for #168, of type Task, labelled `dependencies`, and on the
  troupe roadmap board. #168's description ends with `Closes #<new>`, #172 stays closed as completed, and each of the
  two issues has a comment naming the other

#### Scenario: The next run after the new issue
- **WHEN** a run finds #168 with its closing line to the new issue, and #172 still closed
- **THEN** it opens, edits and comments on nothing

#### Scenario: An issue whose update can't be told
- **WHEN** an open Dependabot pull request's issue was closed as completed, and neither the issue's marker nor its
  title says which update it was for
- **THEN** the issue stays closed, no issue is opened, and the run reports the issue and fails

## MODIFIED Requirements

### Requirement: An update closed without merging closes its issue as not planned
When a Dependabot pull request linked to an open issue is closed without merging, and an hour later no open
Dependabot pull request for the same dependency exists, the run SHALL close the issue as not planned with a comment
naming the pull request. A reopened pull request SHALL reopen an issue closed as not planned; an issue closed as
completed SHALL stay closed while its pull request proposes the same update.

#### Scenario: Dependabot gives up on an update
- **WHEN** a Dependabot pull request is closed without merging, and no successor opens within the hour
- **THEN** the next run after the hour closes its issue as not planned, with a comment naming the pull request

#### Scenario: Waiting for a successor
- **WHEN** a run happens less than an hour after a Dependabot pull request closed without merging
- **THEN** its issue stays open

#### Scenario: A pull request is reopened
- **WHEN** a Dependabot pull request whose issue was closed as not planned is reopened
- **THEN** the next run reopens the issue, and the pull request's description closes it

#### Scenario: A change took the update over
- **WHEN** a change's pull request that closes the issue merges, while Dependabot's pull request is still open for
  the same update
- **THEN** the issue stays closed as completed, and no new issue is opened for Dependabot's pull request

#### Scenario: Merged while the issue stays open
- **WHEN** a Dependabot pull request is merged and its issue is still open
- **THEN** the next run closes the issue as completed, with a comment naming the pull request
