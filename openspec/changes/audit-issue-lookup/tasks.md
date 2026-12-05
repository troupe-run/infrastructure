# Tasks

## 1. Tests first

- [x] 1.1 Add a test to `scripts/tests/test_guard_quality_audit.py` with a fake `gh` that remembers the issues it
  creates (design D2), and run `upkeep()` with advisories twice through `GhIssues`: one `issue create`, then one
  `issue edit` of the created number, and no second create.
  Verify it fails on main's `quality_audit.py` (main's `issue list` call gets nothing from the new fake, so it
  creates twice).
- [x] 1.2 Add tests that `find_open` skips pull requests and other titles, returns the lowest matching number, reads
  every page, and names the repository in the REST path with the `dependencies` label and `state=open`.
  Verify they fail on main's `quality_audit.py`.

## 2. The lookup

- [x] 2.1 Change `GhIssues.find_open` to `gh api --paginate --slurp` on the REST issues list (design D1), and update
  the existing `find_open` test and docstrings that describe the lookup.
  Verify the 1.x tests pass, and `uv run scripts/check.py` passes (ruff, mypy --strict, tests, size).
- [x] 2.2 Run the new `find_open` read-only against the live repository with the owner's gh login
  (`uv run python -c` importing `quality_audit` from `scripts/`).
  Verify it returns the open "Dependency advisories" issue's number, or None when the REST list shows none open.

## Workflow follow-up

- Archive the change on the branch before merging.
- After the merge: the owner approves the plan that delivers `scripts/quality_audit.py` to troupe and website.
- Comment on #482 with the PR and the archived change.
