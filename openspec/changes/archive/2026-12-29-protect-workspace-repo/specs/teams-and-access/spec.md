# Spec Delta

## ADDED Requirements

### Requirement: The Apps' repository lists cover the repositories that need them
The written list of repositories for the infrastructure App SHALL be exactly the protected repositories, and the DCO
App's SHALL include every repository that requires the `DCO` check. `scripts/check.py` SHALL fail when either doesn't
hold, naming the App and the repository. It checks the written lists only: GitHub's own can't be read.

#### Scenario: A protected repository is left out of the infrastructure App's list
- **WHEN** a repository is protected and the infrastructure App's list doesn't name it
- **THEN** `scripts/check.py` fails, naming the App, the repository and the file to add it to

#### Scenario: A repository requires DCO and the DCO App's list leaves it out
- **WHEN** a repository's required checks include `DCO` and the DCO App's list doesn't name it
- **THEN** `scripts/check.py` fails, naming the App, the repository and the file to add it to
