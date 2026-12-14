# Spec Delta

## MODIFIED Requirements

### Requirement: The evaluator's token asks for every permission the merge App is declared with
The workflow SHALL mint the evaluator's token with a permission for each one `oob/` declares for `troupe-run-merge`
(all but `metadata`, which every token has), Variables read included, so the evaluator can read each repository's
`AUTO_MERGE`. A permission the action reads but doesn't declare as an input SHALL still be asked for, as the step's
`INPUT_PERMISSION-*` environment variable.

#### Scenario: The Variables input is dropped
- **WHEN** `INPUT_PERMISSION-ACTIONS-VARIABLES: read` is removed from the token step's environment
- **THEN** the workflow test fails, naming the declared permissions the token no longer asks for

#### Scenario: A run after the switch is on
- **WHEN** the evaluator runs with `AUTO_MERGE=on` in each of the four repositories
- **THEN** it reads each switch without a 403, and reports each repository as `on`
