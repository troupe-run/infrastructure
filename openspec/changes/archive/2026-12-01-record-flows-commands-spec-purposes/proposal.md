# Proposal

Issue: #449.

## Why

troupe-run/troupe#553 (flows, the actor-sequences change) merged on 2026-12-01. It adds two main specs, `flows` and
`commands`, and re-words `performances`' Purpose. Until the record matches, `uv run scripts/oob.py` reports three
differences and the `drift (out of band)` job fails:

- `commands` spec's Purpose isn't recorded
- `flows` spec's Purpose isn't recorded
- `performances` spec's Purpose has changed

troupe#553's own proposal also notes that `cap:config`'s description lists only actors and runtimes, and needs to
name flows once this lands.

## What Changes

- **Two Purposes are recorded and one is updated** in `oob/troupe-spec-purposes.json`, read through `scripts/oob.py`'s
  `purpose()` from troupe's `main` (design D1).
- **`cap:config`'s description names flows**, with the wording the owner chose (design D2). The other labels the
  three specs name keep their descriptions.
- **No label is added, removed or renamed.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Other entries in the Purposes file. troupe#553 changes no other spec's Purpose (task 1.4 checks this with `oob.py`).
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edits are data under existing requirements (the `labels` spec's Purpose record and label descriptions), so
the change sets `skip_specs`, as record-performances-spec-purpose and runtimes-spec-purpose did.

## Impact

- `oob/troupe-spec-purposes.json`: two entries added, one changed.
- `tofu/labels/troupe.json`: `cap:config`'s description (design D2). That is an in-place
  update of troupe's `github_issue_labels`, so the pull request's `plan-pr` run and the apply after the merge need the
  owner's approval, and the board's `config` option stays different until `board descriptions (main)` has run.
- The drift job has been red since troupe#553 merged. This merges promptly.
- #449 is closed by this change's pull request.
