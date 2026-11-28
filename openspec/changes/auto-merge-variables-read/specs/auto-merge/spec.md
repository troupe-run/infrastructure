## ADDED Requirements

### Requirement: The evaluator's token asks for every permission the merge App is declared with
The workflow SHALL mint the evaluator's token with an input for each permission `oob/` declares for
`troupe-run-merge` (all but `metadata`, which every token has), Variables read included, so the evaluator can read each
repository's `AUTO_MERGE`. An input the action warns it doesn't know SHALL still be listed when the action reads it.

#### Scenario: The Variables input is dropped
- **WHEN** `permission-actions-variables: read` is removed from the token step
- **THEN** the workflow test fails, naming the declared permissions the token no longer asks for

#### Scenario: A run after the switch is on
- **WHEN** the evaluator runs with `AUTO_MERGE=on` in the three repositories
- **THEN** it reads each switch without a 403, and reports each repository as `on`
