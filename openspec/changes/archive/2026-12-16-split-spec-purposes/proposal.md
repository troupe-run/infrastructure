# Proposal

Issue: #573.

## Why

troupe-run/troupe#797 splits five troupe specs near the 48 KiB size gate into twelve new ones, and rewrites the
Purposes of three it leaves smaller (its design D5). Once it merges, `uv run scripts/oob.py` reports the twelve as
unrecorded and the three as changed, and the `drift (out of band)` job fails, as it did for `wait-for` and
`run-limits` (#552).

## What Changes

- **Twelve Purposes are recorded** in `oob/troupe-spec-purposes.json`: `agent-questions`,
  `anthropic-runner-failures`, `anthropic-runner-service`, `check-scopes`, `ci-legs`, `claude-code-effects`,
  `claude-code-events`, `claude-code-pausing`, `cli-errors`, `init`, `question-limits` and `status-and-logs`, read
  through `scripts/oob.py`'s `purpose()` (design D1).
- **Three are replaced**: `cli`, `quality-check` and `claude-code-runner`, with the Purposes troupe#797's design D5
  gives them (design D1).
- **The descriptions of the nine labels the fifteen specs name are checked against them** (design D2), and all nine
  are kept.
- **No label is added, removed, renamed or reworded**, so `tofu/` doesn't change and the pull request carries no plan
  to approve.

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. `questions` and `anthropic-runner` keep theirs (troupe#797 D5); task 2.1's
  `oob.py` run against troupe's `main` shows it if any other Purpose moved.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as wait-for-run-limits-purposes and openspec-gate-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: twelve entries added and three replaced (57 to 69 entries).
- The drift job is red from troupe#797's merge until this merges. Before troupe#797 merges it would be red the other
  way (fifteen differences), so this merges after it.
- #573 is closed by this change's pull request.
