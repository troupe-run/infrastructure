# Proposal

Issue: #613.

## Why

troupe's 0.7.0 slices add two main specs: `roles` (troupe-run/troupe#850) and `people` (troupe-run/troupe#857),
which merged on 2026-12-19. Their Purposes aren't recorded, so `uv run scripts/oob.py` reports both as unrecorded,
and the `drift (out of band)` job fails until they are. #613 also asked for a recheck of the Purposes that 0.7.0
might have changed (`actors`, `agent-questions`, `gates`, `config-renames`) once troupe-run/troupe#856 had merged.
It merged on 2026-12-19, and `oob.py` reports no change to any of them (design, Context).

## What Changes

- **The two Purposes are recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()`
  from troupe's `main` (design D1).
- **The three labels the specs name have their descriptions checked against the Purposes** (design D2). These are
  `cap:roles`, `cap:identity` and `cap:config`. The owner chooses the wording of any description that changes.
- **No label is added, removed or renamed.** Labels follow each spec's `Capability:` line (spec: labels).
  `roles` names `cap:roles`, which is already declared. `people` names `cap:identity`, `cap:roles` and `cap:config`,
  and no `cap:people` (design D3).

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`. This change follows their rules unchanged.
- Other entries in the Purposes file. If another troupe change rewrites a Purpose before this merges, task 1.4's
  `oob.py` run shows it, and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement, the `labels` spec's Purpose record, so the change sets
`skip_specs`, as wait-for-run-limits-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: two entries added.
- `tofu/labels/troupe.json`: only the descriptions the owner chooses to reword. If any change, the pull request
  carries a plan, and `oob.py` reports the board's matching Capability options until the apply and
  `board descriptions (main)` have run.
- The drift job stays red until this merges.
- #613 is closed by this change's pull request.
