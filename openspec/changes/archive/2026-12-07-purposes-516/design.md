# Design

## Context

See proposal.md for why. The approach is s11-purposes' (2026-12-06): Purposes read straight from troupe's `main`, and
each label the specs name checked against them.

Evidence read on 2026-12-07:

| | |
|---|---|
| troupe's `main` | 501a011 |
| troupe#687 (`questions`, #515) | merged later on 2026-12-07; troupe's `main` then at a7668a5 |
| `questions`' Capability line | `` `cap:cues`, `cap:escalation`, `cap:cli` `` |
| `actors`' Capability line | `` `cap:actors`, `cap:config` `` |
| `auditions`' Capability line | `` `cap:actors`, `cap:config` `` |
| `config`'s Capability line | `` `cap:config` `` |
| `config-commands`' Capability line | `` `cap:config`, `cap:cli` `` |
| `run-runtime`'s Capability line | `` `cap:runs`, `cap:actor-runners` `` |
| `step-references`' Capability line | `` `cap:flows`, `cap:config`, `cap:cli` `` |
| `oob/troupe-spec-purposes.json` | 47 entries, sorted, none of the five new specs |
| `uv run scripts/oob.py` on this branch's base | the five specs unrecorded and `config` changed, nothing else ("oob: 6 difference(s)") |

The Purposes, through `purpose()`:

> **actors**: Defines the actor, config's first kind: what an actor holds, how a change to one is checked when its
> runner isn't installed, what its runs do when their context fills, and which roles approve its runs, in order.

> **auditions**: The example actors and flow that `troupe init --audition` defines for each runner troupe has: one
> config change made with an identity, each runner's lead and reviewer, and the review flow whose last step waits for a
> person.

> **config** (was "…including across merged branches, and defines the actor, the first kind of config."): Holds a
> theatre's config as events with lineage, works out the config every command uses from them, including across merged
> branches, and checks each change against config's kinds.

> **config-commands**: How the config commands read what a person types: `troupe config set`, `unset`, `mv` and `get`,
> each value typed by the schema at its path, a path that can put any key in brackets and is shown as it's typed, and a
> refused value repeated nowhere.

> **run-runtime**: Says how a run uses its runtime: what the run's start records of it and where each value came from,
> what a rehearsal shows of it, the only environment variables and credential a runner is given, and the credential
> masked in everything troupe keeps from the run.

> **questions** (from a7668a5): Defines questions: the question's shape and its published schema, `ask` as a flow's
> tool step, who a question goes to, how `troupe question` shows it and `troupe answer` answers it and carries the
> performance on, and how status, logs and lineage record and show a question and its answer.

> **step-references**: Defines how a flow's steps get their values: a flow's typed inputs and how a performance is given
> them, step ids, and references in a tool step's `with` to a performance's input or an earlier step's output, how
> they're checked when a flow is set or swept, and how they're resolved when their step starts.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the seven specs name has a description checked against their Purposes.

**Non-Goals:**
- Any other Purpose entry, or any label the seven specs don't name.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from #516
or this design, so the record is exactly what the check compares against. The new keys go where they sort, keeping the
file's keys sorted, and `config`'s value is replaced in place.

### D2. The descriptions stay as they are

| Label | Named by | Description | Why it still covers them |
|---|---|---|---|
| `cap:actors` | actors, auditions | `Who holds a role: an agent or a person, and how each is defined in config` | `actors` is how an actor is defined in config; `auditions` defines example actors |
| `cap:config` | actors, auditions, config, config-commands, step-references | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` | each is a kind, a change to config, or how config is set; "every kind" covers checking changes against the kinds |
| `cap:cli` | config-commands, questions, step-references | `The troupe command line: a thin client over the core, with its flags, output and exit codes` | how `troupe config` reads its arguments, `troupe question` and `troupe answer`, and how a performance is given inputs on the command line |
| `cap:cues` | questions | `What a performance waits on: a time, or a request to a role, raised by gates, tools and escalations` | a question is a request to a role, raised by `ask`, a tool step, that the performance waits on |
| `cap:escalation` | questions | `How an agent gets a decision: research first, then a brief to the role that owns it` | who a question goes to, and the answer that carries the performance on |
| `cap:flows` | step-references | `How actors and tools are arranged: in sequence, in parallel with fork and join, in loops, as swarms` | a flow's inputs and the references between its steps are part of how its steps are arranged |
| `cap:runs` | run-runtime | `Recording each run of an actor with lineage, and reading runs back: status, logs, follow` | what a run's start records of its runtime, and the credential masked in what's kept |
| `cap:actor-runners` | run-runtime | `Running an actor through a runner: launch, limits, cancel, its tool calls, and one trusted outcome` | the environment and credential a runner is launched with |

Read against the merged text, nothing in the seven Purposes falls outside these, so no label changes and there is
nothing to put to the owner.

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges
  first so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** (troupe#687 adds `questions`) → task 1.3's
  `oob.py` run shows it. If troupe#687 has merged by then, its Purpose is added under #515 in the same pull request;
  anything else stops the change for revision.
