# Design

## Context

See proposal.md for why. The approach is value-types-purpose's (2026-12-05): Purposes read straight from troupe's
`main`, since troupe#676 has merged. Like record-flows-commands-spec-purposes (2026-12-01), a label whose description
no longer covers its specs is reworded, with the owner choosing the words.

Evidence read on 2026-12-06:

| | |
|---|---|
| troupe#676 | merged 2026-12-06; troupe's `main` at 40e96d0b |
| `pauses`' Capability line | `` `cap:cues`, `cap:performance`, `cap:cli` `` |
| `tools`' Capability line | `` `cap:flows`, `cap:protocol`, `cap:plugins` `` |
| `oob/troupe-spec-purposes.json` | 42 entries, sorted, no `pauses` or `tools` |
| `tofu/labels/troupe.json` | 36 labels |
| `uv run scripts/oob.py` on this branch's base | `pauses` and `tools` unrecorded, and the unrelated `claude-plugins` projects difference |

The Purposes, through `purpose()`, matching #497's quotes:

> **pauses**: Defines how a performance pauses on a cue and is carried on: what a pause records, `perform` exiting 4,
> `troupe resume` and its refusals, cutting a wait short, and how status and logs show a waiting performance.

> **tools**: Defines tools, mechanical capabilities troupe runs itself: the published contract that declares each
> tool's typed inputs and outputs and whether it pauses, the tool names, a flow's tool steps and how they're checked
> and run, and the `wait` tool.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the two specs name has a description checked against their Purposes.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the two specs don't name.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from #497
or this design, so the record is exactly what the check compares against. `pauses` goes between `openai-runner` and
`performances`, and `tools` between `stages` and `user-docs`, keeping the keys sorted.

### D2. The descriptions

| Label | Named by | Description now | Proposed (characters) | Why |
|---|---|---|---|---|
| `cap:cues` | pauses | `Open requests addressed to a role, with a brief, raised by gates and escalations` | `What a performance waits on: a time, or a request to a role, raised by gates, tools and escalations` (99) | a wait's cue is a time, raised by a tool, not a request to a role |
| `cap:performance` | pauses | `One run of a process: starting, following and ending a performance` | `One run of a process: starting, following, pausing, resuming and ending a performance` (85) | pausing and resuming are new parts of a performance's life |
| `cap:flows` | tools | `How actors are arranged: in sequence, in parallel with fork and join, in loops, and as swarms` | `How actors and tools are arranged: in sequence, in parallel with fork and join, in loops, as swarms` (99) | a step names an actor or a tool |
| `cap:cli` | pauses | unchanged: `The troupe command line: a thin client over the core, with its flags, output and exit codes` | | `troupe resume` and exit 4 are one more command and exit code |
| `cap:protocol` | tools | unchanged: `Strict, language-neutral JSON Schema contracts in protocol/ and each plugin, for every surface` | | the tool contract is one more published schema |
| `cap:plugins` | tools | unchanged: `Ports, transports, the plugin SDK, and how plugins are declared, acquired and trusted` | | the tool contract's types sit beside the others; nothing new about plugins |

Each proposed description is within GitHub's 100 characters. Put to the owner on 2026-12-06, per label: the proposed
wording, their own, or keep (no change, and no plan if all three are kept). The owner chose the proposed wording for
all three, and to keep `cap:cli`, `cap:protocol` and `cap:plugins` (owner decision through the coordinator,
2026-12-06). Task 1.2 applies it.

### D3. troupe#677's specs are recorded by #501; `cap:config` stops listing kinds here

troupe#677 (S11, signal sources) adds three main specs. They were first to join this change (coordinator,
2026-12-06), but the owner is holding troupe#677 until #496 is fixed, and the drift job has been red on `main` since
troupe#676 merged. The owner decided on 2026-12-06 to split them out: #501 records their Purposes once troupe#677
merges, and this change goes ahead without them. The `cap:config` rewording below stays here, since it is decided
and doesn't depend on which kinds exist.

The three are `github-source`, `source-protocol` and `sources`. On troupe#677's head (9ae53ec1) their Capability
lines name `cap:plugins`; `cap:protocol` and `cap:plugins`; and `cap:config` and `cap:plugins`.

| Label | Description | Why |
|---|---|---|
| `cap:config` | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` (98, owner, below) | `sources` is a new config kind, and listing the kinds no longer fits in 100 characters |
| `cap:plugins` | unchanged | a source is a plugin built on the plugin SDK |
| `cap:protocol` | unchanged | the source contract is one more published, strict contract |

`cap:config` read `A theatre's config as events with lineage, merged across branches; kinds: actors, runtimes, flows`
(97). Adding `, sources` makes 106. The owner decided on 2026-12-06 (through the coordinator) to stop listing the
kinds, so the description needn't change with each new kind (troupe#651 adds `theatre` next), and suggested
"A theatre's config, every kind, as events with lineage, merged across branches and projected to files". That is 101
characters; `, projected` in place of `and projected` keeps its meaning within 100. "projected to files" covers
`config-files` and `config-hand-edits`, which name `cap:config` too.

## Risks / Trade-offs

- **The drift job stays red until this merges** (and, with a new description, until the apply). That window is
  accepted (owner, 2026-10-30), since troupe merges first so the record can be read from its `main`.
- **troupe#677 merges before this does** → `oob.py` reports its three specs as unrecorded until #501 lands. That's
  #501's to fix, not this change's.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.4's `oob.py` run shows it, and the
  change stops rather than recording it.
