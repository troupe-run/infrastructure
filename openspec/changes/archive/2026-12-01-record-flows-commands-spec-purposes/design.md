# Design

## Context

See proposal.md for why. The approach is record-performances-spec-purpose's (2026-11-28): Purposes read straight from
troupe's `main`, since troupe#553 has merged. Like runtimes-spec-purpose (2026-11-05), a new config kind means
`cap:config`'s description is reworded, with the owner choosing the words.

Evidence read on 2026-12-01:

| | |
|---|---|
| troupe#553 | merged 2026-12-01; troupe's `main` at 3876e20 (its merge commit) |
| `flows`' Capability line | `` `cap:flows`, `cap:config`, `cap:performance` `` |
| `commands`' Capability line | `` `cap:core-api`, `cap:event-store` `` |
| `performances`' Capability line | `` `cap:runs`, `cap:lineage` `` (unchanged) |
| `oob/troupe-spec-purposes.json` | 39 entries, sorted, no `flows` or `commands` |
| `tofu/labels/troupe.json` | 36 labels |
| troupe#553's proposal | "`cap:config`'s description, which lists only actors and runtimes, needs updating then too" |

The Purposes, through `purpose()`:

> **commands**: Decides whether a command troupe is given may happen, and what it says when it may not: every command
> is decided by a pure decider over its consistency boundary's recorded events, and what only this clone can see can
> refuse a command but never allow one (Decision troupe#562).

> **flows**: Defines a flow in config, an ordered list of steps that each name an actor, and performs it as one
> performance whose steps run in sequence, each building on the work before it, unattended unless a gate stops it.

> **performances**: Records every perform as a performance: one run of your process, with its own id, its start and
> its end, whose steps are runs, so that whatever a perform caused can be found from the performance, and a
> performance id is taken wherever a run id is.

`performances` changes only its last clause, from "a performance id names its run".

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the three specs name has a description checked against their Purposes.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any other label's description.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from #449
or this design, so the record is exactly what the check compares against. `commands` goes between `cli` and
`client-protocol`, `flows` between `flake-hunt` and `gates`, and `performances` is replaced in place, keeping the keys
sorted.

### D2. The descriptions

| Label | Named by | Description | Why |
|---|---|---|---|
| `cap:config` | flows | `A theatre's config as events with lineage, merged across branches; kinds: actors, runtimes, flows` (owner, below) | a flow is config's third kind, after actors and runtimes |
| `cap:flows` | flows | unchanged: `How actors are arranged: in sequence, in parallel with fork and join, in loops, and as swarms` | a sequence is the first of the arrangements it already lists |
| `cap:performance` | flows | unchanged: `One run of a process: starting, following and ending a performance` | a flow is performed as one performance |
| `cap:core-api` | commands | unchanged: `The core's commands and queries, which the CLI, run server and UIs all call` | deciding whether a command may happen is part of the core's commands |
| `cap:event-store` | commands | unchanged: `Append-only text events git can merge, read back in a stable order across branches and forks` | a decider reads a boundary's recorded events back; the store is unchanged |
| `cap:runs` | performances | unchanged | the new clause (a performance id taken where a run id is) is about reading runs back |
| `cap:lineage` | performances | unchanged | the Purpose's change doesn't touch what an event records |

`cap:config` reads `A theatre's config as events with lineage, merged across branches, and its kinds: actors,
runtimes` (98 characters). Adding `, flows` makes 105, over GitHub's 100. Put to the owner on 2026-12-01:

- A (recommended, 97): `A theatre's config as events with lineage, merged across branches; kinds: actors, runtimes, flows`
- B (90): `A theatre's config as events with lineage, merged across branches: actors, runtimes, flows`
- C: keep it. No tofu change and no plan, but a reader looking for where flows are configured wouldn't find them
  under it, the reason the owner rejected keeping it for runtimes.

The owner chose A on 2026-12-01, and to include it in this change's pull request. "kinds:" keeps the earlier wording's
meaning (each is a kind of config) in the 100 characters, and the first half, which `config` and `config-files` are
about, is unchanged. Task 1.2 applies it.

### D3. Merge order

troupe#553 has merged, so the record is read from `main` and the drift job is red until this merges. If the owner
picks A or B, the board's `config` option is then reported until the apply and `board descriptions (main)` have run.

## Risks / Trade-offs

- **The drift job stays red until this merges** (and, with a new description, until the apply). That window is
  accepted (owner, 2026-10-30), since troupe merges first so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.4's `oob.py` run shows it, and the
  change stops rather than recording it.
