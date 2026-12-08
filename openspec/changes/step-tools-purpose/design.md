# Design

## Context

See proposal.md for why. The approach is s11-purposes' (2026-12-06) and purposes-516's (2026-12-07): the Purpose read
straight from troupe's `main`, since troupe#719 has merged, and each label the spec names checked against it.

Evidence read on 2026-12-08:

| | |
|---|---|
| troupe#719 | merged; troupe's `main` at f8f31eec |
| `step-tools`' Capability line | `` `cap:actor-runners`, `cap:flows`, `cap:plugins` `` |
| `oob/troupe-spec-purposes.json` | 53 entries, sorted, no `step-tools` |
| `uv run scripts/oob.py` on this branch's base (fc5a300c) | `step-tools` unrecorded, and nothing else ("oob: 1 difference(s)") |

The Purpose, through `purpose()`:

> **step-tools**: Defines an agent's step tools: `Steps`, which reads back every earlier step of its performance, and
> `Output`, which sets the outputs its actor declares; how an actor declares outputs, how they're checked when set
> and at the run's end, how they're recorded, and how each kind of runner offers the tools.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the spec names has a description checked against its Purpose.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the spec doesn't name.

## Decisions

### D1. The record is the spec's text, read through `purpose()`

The entry is read through `purpose()` from `openspec/specs/step-tools/spec.md` on troupe's `main`, not copied from
#543 or this design, so the record is exactly what the check compares against. `step-tools` goes after
`step-references`, keeping the keys sorted.

### D2. The descriptions stay as they are

| Label | Description | Why it still covers it |
|---|---|---|
| `cap:actor-runners` | `Running an actor through a runner: launch, limits, cancel, its tool calls, and one trusted outcome` | `Steps` and `Output` are tool calls a runner offers its agent, and outputs are checked at the run's end as part of its outcome |
| `cap:flows` | `How actors and tools are arranged: in sequence, in parallel with fork and join, in loops, as swarms` | reading back earlier steps and setting outputs for later ones is how data moves between a flow's steps, as purposes-516 judged for `step-references` |
| `cap:plugins` | `Ports, transports, the plugin SDK, and how plugins are declared, acquired and trusted` | each kind of runner, a plugin, offers the tools through its port |

Read against the merged text, nothing in the Purpose falls outside these, so no label changes and there is nothing to
put to the owner.

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges
  first so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.3's `oob.py` run shows it, and the
  change stops rather than recording it.
