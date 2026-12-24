# Design

## Context

See proposal.md for why. The approach follows spec-purposes-after-remove-gates (2026-12-24). The Purpose is read
straight from troupe's `main`, since troupe#931 has merged, not copied from #676.

Evidence read on 2026-12-25:

| | |
|---|---|
| troupe#931 | merged as 25d2f0d6, troupe's `main` |
| Specs on troupe's `main` | 72, read with `oob.py`'s `spec_documents()`. `spec_labels()` reports nothing. `stale_descriptions()` reports only `step-visits`, unrecorded |
| `oob/troupe-spec-purposes.json` | 71 entries, sorted, without `step-visits` |
| `step-visits`' Capability line | `` `cap:flows`, `cap:performance` `` |
| What reads the record | `scripts/oob.py`'s `stale_descriptions()`, run by the `oob` job in `.github/workflows/tofu.yml` daily and beside every plan of `main` |

The Purpose, without the Capability line:

> **step-visits**: Lets a flow's exits lead back to an earlier step, so work can go round a loop, such as write and
> review, until it's approved. Each run of a step is a visit, numbered from 1, and every step has a visit limit: the
> visit past it doesn't run, so a loop that never settles ends the performance failed instead of running forever.

It is the same text as #676 quotes.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- The labels `step-visits` names have their descriptions checked against it.

**Non-Goals:**
- Changing the drift check, or the order troupe and this repository land in.

## Decisions

### D1. The record is the spec's own text, read through `purpose()`

The entry is written from `purpose()`'s output for `openspec/specs/step-visits/spec.md` on troupe's `main`, so the
record is exactly what the check compares against. It goes between `step-tools` and `wait-for` to keep the keys
sorted.

### D2. The descriptions are kept

| Label | Description | Verdict |
|---|---|---|
| `cap:flows` | `How actors and tools are arranged: in sequence, in parallel with fork and join, in loops, as swarms` | kept: "in loops" is what `step-visits` specifies |
| `cap:performance` | `One run of a process: starting, following, pausing, resuming and ending a performance` | kept: a visit limit ends a performance, which it covers |

## Risks / Trade-offs

- **The drift job stays red until this merges.** troupe's config accepts that in between.
- **Another troupe change touches a Purpose before this merges** → task 1.2's run shows it, and the change records it
  too, saying so in the pull request.
- **`flows`' Purpose still says "unless a gate stops it"**, though troupe#908 removed gates. The record copies troupe's
  text exactly, as the check needs; the wording is troupe's to change.
