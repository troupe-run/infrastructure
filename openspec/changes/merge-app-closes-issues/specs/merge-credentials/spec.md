## MODIFIED Requirements

### Requirement: The merge App is narrow
The App `troupe-run-merge` SHALL have only the repository permissions auto-merge needs to read pull requests, their
checks, reviews, issues and variables, to comment on and label pull requests, to add them to or remove them from the
merge queue, and to close the issues a pull request it queued closes. It SHALL have no organisation permission. Its
permissions SHALL be declared in `oob/` and checked by the drift check.

#### Scenario: The merge App gains a permission
- **WHEN** the App's installation gains a permission on GitHub, such as administration, without the declaration
  changing
- **THEN** the drift check reports the permission and exits non-zero

#### Scenario: The declared merge App matches
- **WHEN** the App has exactly the declared permissions and repository selection
- **THEN** the drift check reports no difference for it

## ADDED Requirements

### Requirement: A pull request the merge App queued closes its issues
The merge queue merges a pull request as the account that queued it, and GitHub closes an issue the pull request
names with a closing keyword only when that account can close it. The App SHALL therefore have "Issues: read and
write", so a pull request it queued closes the issues it names when the queue merges it into the default branch, as
one the owner queued does.

#### Scenario: An auto-merged pull request names its issue
- **WHEN** a pull request whose description says `Closes #n` is queued by the App and the merge queue merges it
- **THEN** issue #n is closed, and its closed event names that pull request as what closed it

#### Scenario: The App is declared without issue writes
- **WHEN** `oob/app-installations.json` declares the merge App with "Issues: read"
- **THEN** the workflow test, which holds the declaration to the issue writes this requirement needs, fails
