## ADDED Requirements

### Requirement: The guide says how to link a blocker in another repository
The org's contributing guide SHALL say that a blocker in another troupe-run repository is linked by its issue URL,
that a pull request can't be a blocker, and SHALL link to the development workflow's section on linking issues.

#### Scenario: A prerequisite in another repository
- **WHEN** an issue can't start until an issue in another troupe-run repository is done
- **THEN** the guide says to link it by the blocker's issue URL, and links to the development workflow's section on
  linking issues

#### Scenario: The prerequisite is a pull request
- **WHEN** the work being waited on is a pull request
- **THEN** the guide says to link the issue that pull request closes
