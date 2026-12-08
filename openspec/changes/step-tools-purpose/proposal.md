# Proposal

Issue: #543.

## Why

troupe-run/troupe#719 (#650, agents get Steps and Output) merged on 2026-12-08 as f8f31eec and adds the `step-tools`
main spec. Until its Purpose is recorded, `uv run scripts/oob.py` reports it as unrecorded and the
`drift (out of band)` job fails, as it did for the signal sources specs (#501).

## What Changes

- **The Purpose is recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()` from
  troupe's `main` (design D1).
- **The descriptions of the three labels the spec names are checked against it** (design D2): `cap:actor-runners`,
  `cap:flows` and `cap:plugins`. All three still cover what the spec adds, so none changes.
- **No label is added, removed, renamed or reworded**, so `tofu/` doesn't change and the pull request carries no plan.

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If troupe changes another spec's Purpose before this merges, task 1.3's `oob.py`
  run shows it, and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as s11-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry added.
- `tofu/`: unchanged; no plan.
- The drift job is red from troupe#719's merge until this merges.
- #543 is closed by this change's pull request.
