# app-tokens Specification

## Purpose

How the workflows of this repository mint GitHub App tokens with `actions/create-github-app-token`: each step names
its App by client ID and gives the action only the inputs its pinned version declares, so a run carries no warning.

## Requirements

### Requirement: An App token step gives the action only the inputs it declares
Every `actions/create-github-app-token` step in this repository's workflows SHALL name its App by `client-id`, never
the deprecated `app-id`, and SHALL give under `with:` only inputs the pinned version's `action.yml` declares. A
permission the action doesn't declare but reads SHALL be passed as the step's `INPUT_PERMISSION-*` environment
variable, so the runner warns about nothing.

#### Scenario: A step names its App by app-id
- **WHEN** a workflow's token step gives `app-id`
- **THEN** this repository's tests fail, naming the workflow, the step and the input

#### Scenario: A step gives an undeclared input
- **WHEN** a workflow's token step gives a `with:` input the pinned `action.yml` doesn't declare, such as
  `permission-issue-types`
- **THEN** this repository's tests fail, naming the input and the environment variable to pass it as instead

#### Scenario: The action is pinned to another version
- **WHEN** a workflow pins the action to a commit other than the one the tests' list of declared inputs was read from
- **THEN** this repository's tests fail, saying to read that version's `action.yml` and update the list

#### Scenario: A run after the change
- **WHEN** the drift job mints its read-only token on `main`
- **THEN** the run has no "Unexpected input" or "deprecated" annotation, and the issue-types check still reads
