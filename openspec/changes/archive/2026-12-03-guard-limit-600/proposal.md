# Proposal: guard-limit-600

## Why

The guard stops a pre-commit check that runs too long and refuses the commit. Its limit, `CHECK_TIMEOUT_SECONDS` in
`scripts/guard.py`, was raised from 600 s to 900 s as a stopgap (#445/#446) while troupe's full check took about
760 s. The owner's decision then was that the limit comes back down once the suite is faster. troupe#587 brought
troupe's local full check down to 418–441 s at a load of 12–22, without dropping any claims. Owner decision
(2026-12-03): the limit goes back to **600 s** (#459).

## What Changes

- `CHECK_TIMEOUT_SECONDS` in `scripts/guard.py` goes from 900 s to 600 s. The file is delivered, so troupe and
  website get it by the guard delivery.
- The development-workflow spec's "never silent and never endless" scenario names a 10-minute default instead of
  15 minutes.
- `docs/development-workflow.md`'s "What a commit runs" says 10 minutes. The agent note about commits stays,
  reworded: Claude Code's 600-second foreground limit now equals the guard's, so a check near the limit would see the
  tool killed at the same moment as the guard's timeout. Running a long commit in the background keeps the guard's
  message saying why the commit was refused. It also gives troupe's current timing (about 7 minutes).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `development-workflow`: the default timeout in "Checks pass before a commit" goes from 15 minutes to 10.

## Impact

- `scripts/guard.py` (delivered): one constant.
- `docs/development-workflow.md`, `openspec/specs/development-workflow/spec.md` (through the archive).
- `scripts/tests/test_guard_docs.py` already derives the docs phrase from the constant, and
  `test_guard_commit_rules.py` checks the default is the constant, so no test changes.
- The delivery plan changes `scripts/guard.py` in troupe and website: 0 to add, 2 to change, 0 to destroy.
- A commit whose check takes between 600 s and 900 s, which passed before, is now refused. troupe's check takes
  about 7 minutes. This repository's and website's are much shorter.
