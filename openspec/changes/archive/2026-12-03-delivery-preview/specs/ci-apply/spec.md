## ADDED Requirements

### Requirement: The delivery preview is a required check that reports on every run
CI SHALL run the delivery preview (spec: guard-delivery) on each ready pull request, in the merge queue, and on
each push to `main`. One required `delivery preview` check SHALL report its result on every run. It passes when
every changed target's checks passed, or when no target would change.

#### Scenario: A draft
- **WHEN** a draft pull request changes `scripts/guard.py`
- **THEN** no target's checks run until it's marked ready

#### Scenario: A pull request that changes no delivered file
- **WHEN** a ready pull request changes only files under `openspec/`
- **THEN** `delivery preview` reports success

#### Scenario: A target's checks fail
- **WHEN** troupe's checks fail during the preview
- **THEN** `delivery preview` fails, naming troupe

#### Scenario: A target's job never got a runner
- **WHEN** a target's preview job fails because GitHub never gave it a runner
- **THEN** `delivery preview` names that as capacity, as `guard tests` does (spec: runner-capacity)
