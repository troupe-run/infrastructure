# Proposal

## Why

troupe's full check now takes about 595 s of tests (8,996 tests, 6 xdist workers), so the guard's 600 s limit stops
commits whenever the machine is loaded: on 2026-11-30 one check passed in 601 s and two commits from troupe#553 were
stopped at 600 s at load 16-32. Owner decision (2026-11-30): raise the limit to 900 s, and bring the suite back down
separately (troupe#587). Issue #445.

## What Changes

- `CHECK_TIMEOUT_SECONDS` in `scripts/guard.py` goes from 600 to 900, so the pre-commit check is stopped after
  15 minutes instead of 10. The message that names the timeout reads the constant, so it says 900s.
- `docs/development-workflow.md` says 15 minutes, and gains a note for agents: Claude Code stops a foreground command
  at 600 s, so a commit whose check can run longer is run with `run_in_background`.
- A test ties the doc's stated limit to the constant, so the two can't drift apart again.
- The spec's "never endless" scenario states the 15-minute default.

## Capabilities

### New Capabilities

### Modified Capabilities
- `development-workflow`: the "Checks pass before a commit" requirement's default check timeout becomes 15 minutes.

## Impact

- `scripts/guard.py` (delivered), `scripts/tests/test_guard_commit_rules.py`, `docs/development-workflow.md`.
- No `tofu/` change, but `scripts/guard.py` is a guard file, so after the merge the `tofu` workflow plans its
  delivery to troupe and website, and the owner approves the apply. The App commits the new guard straight to their
  main branches.
- Closes #445. troupe's own suite speed is troupe#587, not this change.
