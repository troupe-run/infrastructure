# Proposal

Issue: #476.

## Why

troupe-run/troupe#665 (OpenSpec change `value-types`, slice 1 of 0.6.0, closing troupe#646) merged on 2026-12-05 as
237a90c1 and adds a main spec, `value-types`. Until its Purpose is recorded, `uv run scripts/oob.py` reports it as
unrecorded and the `drift (out of band)` job fails, as it did for performances (#425).

## What Changes

- **The Purpose is recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()` from
  troupe's `main` (design D1).
- **The descriptions of `cap:protocol` and `cap:plugins` are kept**, checked against the Purpose (design D2).
- **No label is added, removed or renamed.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If troupe#665 changed another spec's Purpose, task 1.3's `oob.py` run shows it,
  and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as record-performances-spec-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry added.
- `tofu/labels/troupe.json`: unchanged. Nothing under `tofu/` changes, so no plan is needed.
- The drift job is red from troupe#665's merge until this merges (one unrecorded Purpose). This merges promptly.
- #476 is closed by this change's pull request.
