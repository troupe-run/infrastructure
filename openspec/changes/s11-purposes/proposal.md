# Proposal

Issue: #501.

## Why

troupe-run/troupe#677 (S11, signal sources, troupe#656) merged on 2026-12-06 as 9d88532 and adds three main specs,
`github-source`, `source-protocol` and `sources`. Until their Purposes are recorded, `uv run scripts/oob.py` reports
all three as unrecorded and the `drift (out of band)` job fails, as it did for `pauses` and `tools` (#497).

## What Changes

- **The three Purposes are recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()`
  from troupe's `main` (design D1).
- **The descriptions of the three labels the specs name are checked against them** (design D2): `cap:config`,
  `cap:plugins` and `cap:protocol`. All three still cover what the specs add, so none changes.
- **No label is added, removed, renamed or reworded**, so `tofu/` doesn't change and the pull request carries no plan.

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If troupe#677 changed another spec's Purpose, task 1.3's `oob.py` run shows it,
  and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as pauses-tools-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: three entries added.
- `tofu/`: unchanged; no plan.
- The drift job is red from troupe#677's merge until this merges.
- #501 is closed by this change's pull request.
