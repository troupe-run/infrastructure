# Proposal

Issue: #660.

## Why

troupe-run/troupe#908 (troupe#898, archived as `2026-12-24-remove-gates`) merged on 2026-12-24 as 6cb3ffc6. It
removes the `gates` spec, adds `landing-check`, and rewrites `actors`' Purpose so that it no longer covers approvers.
`uv run scripts/oob.py` now reports all three, and the `drift (out of band)` job fails until the record matches
troupe's `main`. The labels' descriptions were written from these Purposes, and three of them still describe gates.

## What Changes

- **The Purpose record matches troupe's `main` for every spec** (design D1). `gates` is removed, `landing-check` is
  added, and `actors` takes its new Purpose, each read through `scripts/oob.py`'s `purpose()`. All 71 specs on
  troupe's `main` were checked this way, and no other entry differs (design, Context).
- **The descriptions of the labels that still describe gates are checked** (design D2). These are `cap:gates` and
  `cap:cues`, which `landing-check` names, and `cap:roles`, which no changed spec names but whose description says
  "gates". The owner chooses the wording of any description that changes. `cap:actors` and `cap:config`, which
  `actors` names, are kept.
- **No label is added, removed or renamed.** `landing-check` names `cap:gates` and `cap:cues`, which are already
  declared. Whether to rename `cap:gates` is the owner's, and isn't part of this change (design D3).

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`. This change follows their rules unchanged.
  #661 follows up a gap this change found. When a spec is removed, the drift check doesn't name the labels whose
  descriptions were written from it, so a description like `cap:roles`' can go stale without being reported.
- Closed milestones whose descriptions mention gates (0.4.0, 0.5.0, 0.7.0). They record what shipped then.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under existing requirements of the `labels` spec: the Purpose record, and descriptions written
from it. So the change sets `skip_specs`, as roles-people-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry removed, one added and one changed (71 entries before and after).
- `tofu/labels/troupe.json`: only the descriptions the owner chooses to reword. If any change, the pull request
  carries a plan, and `oob.py` reports the board's matching Capability options until the apply and
  `board descriptions (main)` have run.
- The drift job stays red until this merges.
- #660 is closed by this change's pull request.
