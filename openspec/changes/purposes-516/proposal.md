# Proposal

Issue: #516.

## Why

troupe's `main` now has five specs whose Purposes aren't recorded here, `actors`, `auditions`, `config-commands`,
`run-runtime` (troupe#689) and `step-references`, and `config`'s Purpose has changed, since `actors` took the actor
out of it. Until the record matches, `uv run scripts/oob.py` reports six differences and the `drift (out of band)` job
fails.

## What Changes

- **The five new Purposes are recorded, and `config`'s is updated**, in `oob/troupe-spec-purposes.json`, read through
  `scripts/oob.py`'s `purpose()` from troupe's `main` (design D1).
- **The descriptions of the six labels the specs name are checked against them** (design D2): `cap:actors`,
  `cap:actor-runners`, `cap:cli`, `cap:config`, `cap:flows` and `cap:runs`. All six still cover what the specs say, so
  none changes.
- **No label is added, removed, renamed or reworded**, so `tofu/` doesn't change and the pull request carries no plan.

Out of scope:
- The `questions` spec's Purpose (#515). troupe#687 hasn't merged, so there's no spec on troupe's `main` to read it
  from; #515 stays open for it.
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as s11-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: five entries added, one changed.
- `tofu/`: unchanged; no plan.
- #516 is closed by this change's pull request; #515 stays open.
