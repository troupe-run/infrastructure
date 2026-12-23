## ADDED Requirements

### Requirement: A delivered workflow never triggers on pull_request_target
A delivered workflow SHALL NOT trigger on `pull_request_target`, which GitHub blocks on a public repository without an
Actions event policy allowing it, since the repositories it reaches hold no such policy. A workflow kept here SHALL
trigger on it only when a policy declared in the drift check allows that event for that workflow. `scripts/check.py`
SHALL fail otherwise, naming the workflow.

#### Scenario: A delivered workflow on pull_request_target
- **WHEN** a delivered workflow triggers on `pull_request_target`, even with a declared policy naming it
- **THEN** `scripts/check.py` fails, naming the workflow and saying its targets hold no policy

#### Scenario: A new workflow on pull_request_target
- **WHEN** a change adds a workflow here that triggers on `pull_request_target`, and no declared policy names it
- **THEN** `scripts/check.py` fails, naming the workflow and saying GitHub won't start it without a policy

#### Scenario: The pull request plan
- **WHEN** `scripts/check.py` runs on `main`
- **THEN** `tofu-pr-plan.yml` passes, since the declared "pull request plan" policy allows it
