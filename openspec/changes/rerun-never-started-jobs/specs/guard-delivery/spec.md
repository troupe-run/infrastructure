## ADDED Requirements

### Requirement: The runner-capacity script and workflow are delivered with the guard's files
The script that recognises a job that never got a runner, and the workflow that re-runs and reports such runs (spec:
runner-capacity), SHALL be among the guard's delivered files. Then every governed repository judges never-started
jobs by one definition, and the definition changes only here.

#### Scenario: troupe and website get the capacity files
- **WHEN** a change to `scripts/runner_capacity.py` or `.github/workflows/rerun-capacity.yml` is merged here and its
  plan applied
- **THEN** troupe and website each get a delivery commit with the new content, and their delivered lists name both
  files

#### Scenario: A change to a delivered capacity file runs the guard's legs
- **WHEN** a pull request here changes `scripts/runner_capacity.py`
- **THEN** its CI runs the guard's tests on every OS, as for any other delivered file
