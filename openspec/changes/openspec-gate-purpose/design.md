# Design

## Context

See proposal.md for why. The approach is wait-for-run-limits-purposes' (2026-12-13): the Purpose read straight from
troupe's `main`, since the troupe pull request has merged, and the label it names checked against it.

Evidence read on 2026-12-13:

| | |
|---|---|
| troupe#770 | merged 2026-12-13 as 72d9d968, troupe's `main` at that commit |
| `openspec-gate`'s Capability line | `` `cap:development` `` |
| troupe's `openspec/specs/` on `main` | 57 specs |
| `oob/troupe-spec-purposes.json` | 56 entries, sorted, no `openspec-gate` |
| `tofu/labels/troupe.json` | 36 labels |
| `uv run scripts/oob.py` on this branch's base (19cffd22) | `openspec-gate` unrecorded, nothing else ("oob: 1 difference(s)") |

The Purpose to record:

> **openspec-gate**: The `openspec strict` gate in troupe's `scripts/check.py`: it validates OpenSpec strictly,
> locally, with exactly the OpenSpec version the guard pins on GitHub, refuses when it can't have that version, and
> leaves the validation to the guard job on CI.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- The label the spec names has a description checked against its Purpose.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the spec doesn't name.

## Decisions

### D1. The record is the spec's text, read through `purpose()`

The entry is read through `purpose()` from `openspec/specs/openspec-gate/spec.md` on troupe's `main`, not copied from
this design, so the record is exactly what the check compares against. It goes between `openai-runner` and `pauses`,
keeping the keys in the file's sorted order.

### D2. The description

| Label | Named by | Description now | Verdict |
|---|---|---|---|
| `cap:development` | openspec-gate | `How troupe itself is built, tested, released and installed: the check, flaky tests, Python versions` | kept: the `openspec strict` gate is a gate of "the check" (`scripts/check.py`), which the description names first |

The description is 99 characters, so naming the gate as well would mean dropping something it covers now; and the
gate is part of the check, not a new area. The alternative, rewording to name OpenSpec validation, would be the
owner's choice of words and isn't needed for the record to match.

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges first
  so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.3's `oob.py` run shows it, and the
  change stops rather than recording it.
