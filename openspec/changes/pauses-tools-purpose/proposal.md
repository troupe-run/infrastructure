# Proposal

Issue: #497.

## Why

troupe-run/troupe#676 (OpenSpec change `pause-and-resume`, slice 2 of 0.6.0, troupe#647) merged on 2026-12-06 as
40e96d0b and adds two main specs, `pauses` and `tools`. Until their Purposes are recorded, `uv run scripts/oob.py`
reports both as unrecorded and the `drift (out of band)` job fails, as it did for `value-types` (#476).

## What Changes

- **The two Purposes are recorded** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s `purpose()`
  from troupe's `main` (design D1).
- **The descriptions of the six labels the specs name are checked against them** (design D2). `cap:cli`,
  `cap:protocol` and `cap:plugins` are kept. `cap:cues`, `cap:flows` and `cap:performance` no longer covered what the
  specs add (a cue that is a time raised by a tool, steps that are tools, pausing and resuming a performance), and are
  reworded as the owner chose (design D2).
- **No label is added, removed or renamed.**
- **troupe#677's three new specs are recorded in this change too** (signal sources, S11), once it merges: their
  Purposes are read from troupe's `main` the same way, and the labels they name checked (design D3; coordinator,
  2026-12-06). The pull request isn't marked ready until then. `sources` is a new config kind, so `cap:config`'s
  description stops listing the kinds, as the owner decided (design D3).

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. If troupe#676 changed another spec's Purpose, task 1.4's `oob.py` run shows it,
  and the change is revised.
- `oob.py`'s report that the projects declaration doesn't list `claude-plugins`, which isn't this change's.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as value-types-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: two entries added, and three more once troupe#677 merges.
- `tofu/labels/troupe.json`: four descriptions changed, as the owner chose. The pull request carries a plan, and the board's matching options are reported by `oob.py` until the apply and
  `board descriptions (main)` have run.
- The drift job is red from troupe#676's merge (and troupe#677's) until this merges.
- #497 is closed by this change's pull request.
