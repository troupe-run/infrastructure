# Spec Delta

## ADDED Requirements

### Requirement: The delivered-wording rule refuses
In a repository that receives the guard, a flag from the `delivered-wording` rule SHALL refuse: the commit hook SHALL
refuse the commit, and the `guard` check SHALL fail, under the rule's name, listing every copy and what to import
instead.

#### Scenario: A commit adds a test that copies wording
- **WHEN** a contributor in website commits a change to `scripts/tests/test_ci_scope.py` that asserts a `ci_paths.py`
  sentence of at least 5 words
- **THEN** the commit is refused under `delivered-wording`, naming the file and line, the words, and what to import
  instead

#### Scenario: The check on a pull request that copies wording
- **WHEN** a troupe pull request changes a test that copies delivered wording
- **THEN** the `guard` check fails under `delivered-wording`, naming the file and line

#### Scenario: A test that builds its text from the delivered script
- **WHEN** a troupe commit changes a test whose expected text comes from `runner_capacity.next_step`
- **THEN** the commit is made, with no refusal or warning

## REMOVED Requirements

### Requirement: The delivered-wording rule warns until the targets are clean
**Reason**: every receiving repository's tests now build delivered wording from the delivered files (troupe#940,
website#260, claude-plugins#24), and a measurement on each target's `main` finds no copies.
**Migration**: a target's test that copies delivered wording is now refused; build the text from the delivered script
(docs/delivery-preview.md, "Testing a delivered script in a target").
