# Proposal

## Why

Two of this repository's own checks fail where they shouldn't, or don't fail where they should.

- **#547:** `scripts/check-paths.toml` skips `openspec/**`, saying no gate reads it. The size gate does: it excludes
  only `openspec/changes/archive/**`, so it measures the main specs and the active changes. On #546 the archive commit
  grew `openspec/specs/development-workflow/spec.md` past its ceiling, the commit guard skipped the check, and only CI
  caught it, after the pull request was ready, costing another push and plan.
- **#545:** `test_every_force_is_judged_and_no_ordinary_push_is` uses Hypothesis's default 200 ms deadline, and each
  forcing example runs four `git` commands. At a 1-minute load of 17 one example took 370 ms and the full check
  failed on timing alone.

## What Changes

- `openspec/**` moves out of `[skip]` into a scope, `openspec`, that no test is tagged with. A commit staging only
  OpenSpec files then runs `check.py --scope openspec`: every gate, the size gate included, and no tests.
- A test pins it: no tracked file the size gate measures is in `[skip]`. It fails on the declaration as it is today.
- The force-push property test gets a deadline set from measurements, as one named constant in
  `scripts/tests/subprocess_deadline.py` whose docstring gives the measurements and the reason. The guard does no
  redundant work in those examples (four `git` reads, each needed), so there's no cause to fix beyond process start-up
  under load.
- `scripts/tests/conftest.py` loads a check that fails any Hypothesis test that starts a subprocess while on the
  default deadline, naming the constant to use, so a new one can't bring the flake back.
- The workflow doc's sentence on what this repository skips says it scopes `openspec/**` instead, and its example
  declaration no longer skips a path the size gate measures.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `quality-gates`: two ADDED requirements. The local check runs the gates for every file the size gate measures,
  and a property test whose examples start subprocesses carries a deadline set from measurements.

## Impact

- `scripts/check-paths.toml`, `scripts/tests/conftest.py`, a new `scripts/tests/subprocess_deadline.py` and its test,
  `scripts/tests/test_guard_force_push.py`, a new test of the declaration, and `docs/development-workflow.md` (the file
  is 1 byte under its ceiling, so the edit can't grow it).
- No delivered file changes: `scripts/guard.py` and `scripts/guard_pytest.py` are untouched, and `check-paths.toml` and
  `scripts/tests/` are this repository's own. No target in `guard_targets` sees a change.
- `scripts/plan_needed.py` plans this pull request: `scripts/check-paths.toml` isn't on its never-read list. The plan
  should show no changes, since OpenTofu reads none of these files.
- Commits that stage only `openspec/` now run every gate but the tests, where they ran nothing. troupe and website keep
  their own declarations, which this change doesn't touch.
