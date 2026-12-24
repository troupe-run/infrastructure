# Proposal

Issue: #676.

## Why

troupe-run/troupe#931 (troupe#899, archived as `2026-12-24-step-loops`) merged as 25d2f0d6. It moves the five visit
requirements out of `flows`, which had gone over the size gate, into a new spec, `step-visits`. `uv run scripts/oob.py`
now reports that spec's Purpose as unrecorded, and the `drift (out of band)` job fails until the record matches
troupe's `main`.

## What Changes

- **The Purpose record matches troupe's `main` for every spec** (design D1). `step-visits` is added, read through
  `scripts/oob.py`'s `purpose()`. All 72 specs on troupe's `main` were checked the same way, through the drift job's
  own `spec_labels()` and `stale_descriptions()`, and no other entry differs (design, Context).
- **The descriptions of the labels `step-visits` names are checked and kept** (design D2). `cap:flows` already says
  "in loops", and `cap:performance` covers a performance that ends.
- **No label is added, removed or renamed.**

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`. This change follows their rules unchanged. The lag
  between a troupe spec landing and its record here is the accepted order (troupe's pull request merges first), and
  the drift job reports it, so it isn't silent. #661 is the open gap for a removed spec.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under existing requirements of the `labels` spec, so the change sets `skip_specs`, as
spec-purposes-after-remove-gates did.

## Impact

- `oob/troupe-spec-purposes.json`: one entry added (71 entries before, 72 after).
- `tofu/` is unchanged, so the pull request's plan and `main`'s plan show no changes.
- #676 is closed by this change's pull request.
