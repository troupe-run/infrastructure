## MODIFIED Requirements

### Requirement: The Dependabot issues App is narrow
The App `troupe-run-dependabot` SHALL have only these repository permissions: issues read/write, pull requests
read/write, Dependabot alerts read, and metadata read. It SHALL have no organisation permission. Its installation SHALL
select repositories and SHALL cover troupe, website, infrastructure and claude-plugins. Its permissions and repository
selection SHALL be checked by the drift check, and its repository list by hand (spec: teams-and-access).

#### Scenario: The App gains a permission
- **WHEN** the App's installation gains a permission on GitHub, such as contents write, without the declaration
  changing
- **THEN** the drift check reports the permission and exits non-zero

#### Scenario: The App is switched to all repositories
- **WHEN** the App's installation is changed to all repositories
- **THEN** the drift check reports it and exits non-zero

#### Scenario: The App gains a repository
- **WHEN** a repository other than troupe, website, infrastructure and claude-plugins, such as `.github`, is added to
  the App's installation
- **THEN** the next hand check of its repository list, made by any change that depends on it, finds it, and it's
  removed or the declaration is changed in a pull request

#### Scenario: The declared App matches
- **WHEN** the App has exactly the declared permissions and repository selection
- **THEN** the drift check reports no difference for it

#### Scenario: The App loses its alerts permission
- **WHEN** the App's Dependabot alerts permission is removed on GitHub, or lowered to none, without the declaration
  changing
- **THEN** the drift check reports the permission and exits non-zero

### Requirement: The App's token can't change code or merge
A token minted for the App SHALL be able to open, edit, comment on, close and reopen issues, and edit a pull request's
description, in the repositories it's installed on. It SHALL NOT be able to push to any branch, merge a pull request,
or change a workflow, a ruleset or a setting.

#### Scenario: Merging with the App's token
- **WHEN** a run tries to merge a Dependabot pull request with the App's token
- **THEN** GitHub refuses it, for want of contents write

#### Scenario: Pushing with the App's token
- **WHEN** a run tries to push a commit to any branch in troupe, website, infrastructure or claude-plugins with the
  App's token
- **THEN** GitHub refuses it
