# Spec Delta

## ADDED Requirements

### Requirement: The guide says how a pull request into workspace differs
The guide's account of how work flows SHALL say that workspace has no OpenSpec changes and no Claude review, and that
its one required check is DCO.

#### Scenario: Someone fixes a typo in workspace
- **WHEN** a contributor to workspace reads how work flows
- **THEN** it tells them a signed-off pull request is enough, with no OpenSpec change to write and no review to wait for

#### Scenario: The case is dropped from the guide
- **WHEN** a change removes workspace's case from the guide's account of how work flows
- **THEN** `scripts/check.py` fails
