# Spec Delta

## MODIFIED Requirements

### Requirement: The milestones go to every managed repository
The repositories that get the milestones SHALL be exactly the managed repositories whose `main` is protected, and
`scripts/check.py` SHALL fail when the two differ, naming each repository that is in one and not the other.

#### Scenario: A new managed repository
- **WHEN** a managed repository with a ruleset on `main` is added and the milestone repository list isn't updated
- **THEN** `scripts/check.py` fails, naming the repository and the file to add it to

#### Scenario: A repository that isn't protected yet
- **WHEN** a managed repository has no ruleset on `main` and the milestone repository list names it
- **THEN** `scripts/check.py` fails, naming the repository
