# Proposal

Issue: #552.

## Why

troupe-run/troupe#757 (`wait-for`, troupe#657) and troupe-run/troupe#755 (`run-limits`, troupe#753) merged on
2026-12-12 and each adds a main spec. Their Purposes aren't recorded, so `uv run scripts/oob.py` reports both as
unrecorded and the `drift (out of band)` job fails (run 49043829911, 2026-12-13), as it did for `pauses` and `tools`
(#497).

## What Changes

- **The two Purposes are recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()`
  from troupe's `main` (design D1).
- **The descriptions of the six labels the specs name are checked against them** (design D2). `cap:flows`,
  `cap:plugins`, `cap:actor-runners`, `cap:config` and `cap:settings` already cover what the specs add, and are kept.
  `cap:cues` didn't cover waiting on an outside event, and is reworded as the owner chose (design D2).
- **No label is added, removed or renamed.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If another troupe change rewrites a Purpose before this merges, task 1.4's
  `oob.py` run shows it, and the change is revised.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as pauses-tools-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: two entries added.
- `tofu/labels/troupe.json`: `cap:cues`'s description, reworded as the owner chose. The pull request
  carries a plan, and `oob.py` reports the board's `cues` option until the apply and `board descriptions (main)` have
  run.
- The drift job is red from troupe#757's merge until this merges.
- #552 is closed by this change's pull request.
