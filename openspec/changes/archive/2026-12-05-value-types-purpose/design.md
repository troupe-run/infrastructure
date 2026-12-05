# Design

## Context

See proposal.md for why. The approach is record-performances-spec-purpose's (2026-11-28): one spec, read straight
from troupe's `main`, since troupe#665 has merged.

Evidence read on 2026-12-05:

| | |
|---|---|
| troupe#665 | merged 2026-12-05; troupe's `main` at 237a90c1 |
| `purpose()` of `openspec/specs/value-types/spec.md` on `main` | exactly #476's quote |
| `value-types`' Capability line | `` `cap:protocol`, `cap:plugins` `` |
| `oob/troupe-spec-purposes.json` | 41 entries, no `value-types` |

The Purpose:

> **value-types**: The typed values that flow inputs, tool inputs and outputs, agent outputs and questions' answers
> use: the eight types, how a value of each is given, parsed, checked and recorded, and how a malformed declaration or
> value is refused. The protocol's schema is the source of truth, and the plugin SDK holds the one implementation that
> core and plugins share.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- The labels the new spec names have descriptions checked against its Purpose.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label's description.

## Decisions

### D1. The record is the spec's text, read through `purpose()`

The entry is read through `purpose()` from `openspec/specs/value-types/spec.md` on troupe's `main`. It isn't copied
from #476 or from this design, so the record is exactly what the check compares against. `value-types` goes between
`user-docs` and `vcs`, keeping the keys sorted.

### D2. The descriptions of `cap:protocol` and `cap:plugins` are kept

| Label | Description (unchanged) | What the spec adds, already covered |
|---|---|---|
| `cap:protocol` | `Strict, language-neutral JSON Schema contracts in protocol/ and each plugin, for every surface` | the value types' protocol schema, the source of truth for every typed value |
| `cap:plugins` | `Ports, transports, the plugin SDK, and how plugins are declared, acquired and trusted` | the plugin SDK's one implementation of the value types, shared by core and plugins |

The schema is one more strict JSON Schema contract in `protocol/`, and the implementation lives in the plugin SDK,
which `cap:plugins` names. Naming typed values in either would add nothing a reader choosing a label needs.

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges
  first so this record can be read from its `main`.
