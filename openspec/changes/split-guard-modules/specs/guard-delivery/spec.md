## ADDED Requirements

### Requirement: The guard's modules are delivered with it
The guard SHALL be able to span several files, and every file it imports from this repository SHALL be one of its
delivered files, so a fresh clone of each governed repository runs every hook. A module the guard imports that isn't
delivered SHALL fail this repository's tests before any delivery.

#### Scenario: A fresh clone of a target runs the guard
- **WHEN** a plan that delivers the guard is applied, and troupe, website or claude-plugins is cloned afresh
- **THEN** each of the guard's entry points (`pre-commit`, `commit-msg`, `pre-push`, `claude-pre-tool-use`,
  `claude-session-start`, `ci`, `check-scope`) runs there, with nothing to install

#### Scenario: A module added to the guard but not delivered
- **WHEN** a change here makes `scripts/guard.py` import a new `scripts/guard_*.py` module without adding it to the
  delivered files
- **THEN** this repository's tests fail, naming the module, before the change can merge

#### Scenario: A module's change runs the guard's legs
- **WHEN** a pull request here changes only one of the guard's modules
- **THEN** CI runs every leg the guard's tests need, as for a change to `scripts/guard.py`
