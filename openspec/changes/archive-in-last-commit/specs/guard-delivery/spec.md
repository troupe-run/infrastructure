## ADDED Requirements

### Requirement: The CI paths script is delivered with the guard's files
The script that says which paths a pull request's CI scopes by (spec: ci-apply, "A ready pull request's OpenSpec-only
push runs only what that push changed") SHALL be among the guard's delivered files, so every governed repository's
CI decides it by one definition, changed only here.

#### Scenario: Every target gets the script
- **WHEN** a change to `scripts/ci_paths.py` is merged here and its plan applied
- **THEN** troupe, website and claude-plugins each get a delivery commit with the new content, and their delivered
  lists name it

#### Scenario: A change to the script runs the guard's legs
- **WHEN** a pull request here changes `scripts/ci_paths.py`
- **THEN** its CI runs the guard's tests on every OS, as for any other delivered file
