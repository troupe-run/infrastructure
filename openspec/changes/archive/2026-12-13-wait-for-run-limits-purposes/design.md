# Design

## Context

See proposal.md for why. The approach is pauses-tools-purpose's (2026-12-06): Purposes read straight from troupe's
`main`, since both troupe pull requests have merged, and a label whose description no longer covers its specs is
reworded with the owner choosing the words.

Evidence read on 2026-12-13:

| | |
|---|---|
| troupe#757, troupe#755 | merged 2026-12-12 as 9278916b and d4329eab; troupe's `main` at 3eee4aaa |
| `wait-for`'s Capability line | `` `cap:flows`, `cap:cues`, `cap:plugins` `` |
| `run-limits`' Capability line | `` `cap:actor-runners`, `cap:config`, `cap:settings` `` |
| `oob/troupe-spec-purposes.json` | 54 entries, sorted, no `wait-for` or `run-limits` |
| `tofu/labels/troupe.json` | 36 labels |
| `uv run scripts/oob.py` on this branch's base (dd8a3ef3) | `run-limits` and `wait-for` unrecorded, nothing else ("oob: 2 difference(s)") |

#552 said both specs' Purposes were only the Capability line. On troupe's `main` now each has a paragraph after it,
and those are what's recorded:

> **wait-for**: Defines `wait-for`: a flow step, or an agent's call mid-step, that waits for a pull request outside
> troupe to be opened, ready, blocked, merged or closed; when troupe asks its source (as it starts and once on each
> `troupe resume`), what it records of each answer, its time limit, and what the next step is told.

> **run-limits**: Defines how each limit an actor's run is held to resolves through the per-run flag, the flow step,
> the actor, the theatre, the environment and troupe's default, capped by policy; what's refused; and what a run
> records about the limits it ran under.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the two specs name has a description checked against their Purposes.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the two specs don't name.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from this
design, so the record is exactly what the check compares against. `run-limits` goes between `run-workspaces` and
`runner-protocol`, and `wait-for` after `vcs`, keeping the keys in the file's sorted order.

### D2. The descriptions

| Label | Named by | Description now | Verdict |
|---|---|---|---|
| `cap:flows` | wait-for | `How actors and tools are arranged: in sequence, in parallel with fork and join, in loops, as swarms` | kept: `wait-for` is a tool, arranged as a flow's step |
| `cap:plugins` | wait-for | `Ports, transports, the plugin SDK, and how plugins are declared, acquired and trusted` | kept: the source `wait-for` asks is a plugin (github-source) |
| `cap:cues` | wait-for | `What a performance waits on: a time, or a request to a role, raised by gates, tools and escalations` | doesn't cover what `wait-for` waits on: an event in a system outside troupe |
| `cap:actor-runners` | run-limits | `Running an actor through a runner: launch, limits, cancel, its tool calls, and one trusted outcome` | kept: names limits |
| `cap:config` | run-limits | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` | kept: `runs` on a step, an actor and the theatre is config |
| `cap:settings` | run-limits | `Named settings with one default each, and how project, user and house levels layer` | kept: a limit is a setting with a default, resolved through layers |

Proposed for `cap:cues` (98 characters), asked of the owner through the coordinator on 2026-12-13:
`What a performance waits on: a time, an outside event or a request to a role, from gates and tools`. It drops
"escalations" to fit 100 characters; `questions`' `ask`, the escalation that raises a cue, is a tool step, so "tools"
covers it. The alternative was to keep the description, accepting that it doesn't mention outside events. The owner
chose the proposed wording on 2026-12-13 (through the coordinator), and left the other five labels as they are.

## Risks / Trade-offs

- **The drift job stays red until this merges** (and, with a new description, until the apply and the board job).
  That window is accepted (owner, 2026-10-30), since troupe merges first so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.4's `oob.py` run shows it, and the
  change stops rather than recording it.
