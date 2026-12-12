## ADDED Requirements

### Requirement: Every managed repository has the mutation report's label
`mutate`, which asks for a fresh run of a pull request's mutation report, SHALL be declared once with the workflow's
labels, and SHALL be part of every managed repository's label set, with the same colour and description in each.

#### Scenario: A plan adds it
- **WHEN** a plan runs for troupe, which has no `mutate` label on GitHub
- **THEN** the plan shows `mutate` being created there, with the declared colour and description

#### Scenario: The same in each repository
- **WHEN** the plan's labels for troupe, infrastructure and website are compared
- **THEN** `mutate` has the same colour and description in each
