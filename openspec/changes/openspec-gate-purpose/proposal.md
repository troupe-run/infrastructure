# Proposal

Issue: #557.

## Why

troupe-run/troupe#770 (troupe#759) merged on 2026-12-13 and adds a main spec, `openspec-gate`. Its Purpose isn't
recorded, so `uv run scripts/oob.py` reports it as unrecorded and the `drift (out of band)` job fails, as it did for
`wait-for` and `run-limits` (#552).

## What Changes

- **The Purpose is recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()` from
  troupe's `main` (design D1).
- **The description of the one label the spec names, `cap:development`, is checked against it** (design D2), and kept:
  it already names "the check", which the `openspec strict` gate is part of.
- **No label is added, removed, renamed or reworded.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If another troupe change rewrites a Purpose before this merges, task 1.3's
  `oob.py` run shows it, and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as wait-for-run-limits-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry added.
- Nothing under `tofu/` changes, so the pull request's plan has nothing to apply and the drift job passes once this
  merges.
- The drift job is red from troupe#770's merge until this merges.
- #557 is closed by this change's pull request.
