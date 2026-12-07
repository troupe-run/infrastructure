# Proposal

Issues: #516, and #515 since troupe#687 merged.

## Why

troupe's `main` now has five specs whose Purposes aren't recorded here, `actors`, `auditions`, `config-commands`,
`run-runtime` (troupe#689) and `step-references`, and `config`'s Purpose has changed, since `actors` took the actor
out of it. troupe#687 (2026-12-07) then added `questions` (#515). Until the record matches, `uv run scripts/oob.py`
reports these differences and the `drift (out of band)` job fails.

## What Changes

- **The six new Purposes are recorded (with `questions`), and `config`'s is updated**, in `oob/troupe-spec-purposes.json`, read through
  `scripts/oob.py`'s `purpose()` from troupe's `main` (design D1).
- **The descriptions of the eight labels the specs name are checked against them** (design D2): `cap:actors`,
  `cap:actor-runners`, `cap:cli`, `cap:config`, `cap:cues`, `cap:escalation`, `cap:flows` and `cap:runs`. All eight
  still cover what the specs say, so none changes.
- **No label is added, removed, renamed or reworded**, so `tofu/` doesn't change and the pull request carries no plan.

Out of scope:
- `scripts/oob.py`, `oob/README.md` and `docs/standard-changes.md`, whose rules this change follows unchanged.
- Editing troupe-run/troupe's files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The edit is data under an existing requirement (the `labels` spec's Purpose record), so the change sets
`skip_specs`, as s11-purposes did.

## Impact

- `oob/troupe-spec-purposes.json`: six entries added, one changed.
- `tofu/`: unchanged; no plan.
- #516 and #515 are closed by this change's pull request.
