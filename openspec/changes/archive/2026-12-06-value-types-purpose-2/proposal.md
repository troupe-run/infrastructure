# Proposal

Issue: #510.

## Why

troupe-run/troupe#682 (troupe#648, the wait-until zone seam) merged on 2026-12-06 as 9ec6d67e and changed the
`value-types` spec's Purpose: "the eight types" became "the value types". No Purpose was added. Until the record
matches, `uv run scripts/oob.py` reports the `value-types` Purpose as changed and the `drift (out of band)` job fails.

## What Changes

- **The `value-types` entry is updated** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s
  `purpose()` from troupe's `main` (design D1).
- **The descriptions of `cap:protocol` and `cap:plugins` are kept**, checked against the new Purpose (design D2). The
  spec's Capability line is unchanged.
- **No label is added, removed or renamed.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If troupe#682 changed another spec's Purpose, task 1.3's `oob.py` run shows it,
  and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as value-types-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry changed.
- `tofu/labels/troupe.json`: unchanged. Nothing under `tofu/` changes, so no plan is needed.
- The drift job is red from troupe#682's merge until this merges. This merges promptly.
- #510 is closed by this change's pull request.
