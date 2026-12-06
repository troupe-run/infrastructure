# Design

## Context

See proposal.md for why. The approach is value-types-purpose's (2026-12-05): one spec, read straight from troupe's
`main`, since troupe#682 has merged.

Evidence read on 2026-12-06:

| | |
|---|---|
| troupe#682 | merged 2026-12-06; troupe's `main` at 9ec6d67e |
| `purpose()` of `openspec/specs/value-types/spec.md` on `main` | exactly #510's quote |
| `value-types`' Capability line | `` `cap:protocol`, `cap:plugins` `` (unchanged) |
| `oob/troupe-spec-purposes.json` | `value-types` reads "the eight types"; otherwise identical to the new Purpose |

The new Purpose:

> **value-types**: The typed values that flow inputs, tool inputs and outputs, agent outputs and questions' answers
> use: the value types, how a value of each is given, parsed, checked and recorded, and how a malformed declaration or
> value is refused. The protocol's schema is the source of truth, and the plugin SDK holds the one implementation that
> core and plugins share.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs or Purposes once this merges.
- The labels the spec names have descriptions checked against its new Purpose.

**Non-Goals:**
- Making the drift job tolerate a changed Purpose.
- Any other Purpose entry, or any label's description.

## Decisions

### D1. The record is the spec's text, read through `purpose()`

The entry is read through `purpose()` from `openspec/specs/value-types/spec.md` on troupe's `main`. It isn't copied
from #510 or from this design, so the record is exactly what the check compares against. The key stays where it is.

### D2. The descriptions of `cap:protocol` and `cap:plugins` are kept

The Purpose no longer counts the types, which neither description mentioned. value-types-purpose's D2 still holds:
the schema is one more strict JSON Schema contract in `protocol/` (`cap:protocol`), and the implementation lives in
the plugin SDK (`cap:plugins`).

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges
  first so this record can be read from its `main`.
