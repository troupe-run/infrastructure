# Design

## Context

See proposal.md for why. The approach follows roles-people-purposes (2026-12-20). The Purposes are read straight from
troupe's `main`, since troupe#908 has merged. A label whose description no longer covers its specs is reworded, and
the owner chooses the words.

Evidence read on 2026-12-24:

| | |
|---|---|
| troupe#908 | merged 2026-12-24 as 6cb3ffc6. troupe's `main` is at 19fff414 |
| Specs on troupe's `main` | 71. Each was read through `purpose()` and compared with its record. Only `actors` (changed), `landing-check` (unrecorded) and `gates` (recorded, no spec) differ |
| `oob/troupe-spec-purposes.json` | 71 entries, sorted, with `gates` and without `landing-check` |
| `landing-check`'s Capability line | `` `cap:gates`, `cap:cues` `` (troupe's design D11: "the labels that exist; renaming a label is infrastructure's") |
| `actors`' Capability line | `` `cap:actors`, `cap:config` `` |
| Label descriptions that mention gates | `cap:gates`, `cap:cues`, `cap:roles`. `cap:collaboration` and `cap:lineage` say "approvals", which troupe still has (landing approvals, ask steps) |
| What reads the record | `scripts/oob.py`'s `stale_descriptions()`, run by the `oob` job in `.github/workflows/tofu.yml` daily and beside every plan of `main`. It fails on any difference, so this drift isn't silent |

The Purposes, without the Capability line:

> **actors**: Defines the actor, config's first kind: what an actor holds, how a change to one is checked when its
> runner isn't installed, and what its runs do when their context fills.

> **landing-check**: troupe's built-in check at a flow's landing: when a flow ends by landing, troupe applies the whole
> of its work to the working tree, all or nothing, and records the outcome as its own. A conflict waits for a person
> to accept or discard the work, and every outcome reads the same in perform, status, logs and lineage.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label that still describes gates has its description checked against what troupe now has.

**Non-Goals:**
- Changing the drift check. #661 follows up the gap that let `cap:roles` go unflagged.
- Renaming or removing `cap:gates` (D3).

## Decisions

### D1. The record is the specs' own text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from this
design, so the record is exactly what the check compares against. `gates` is removed. `landing-check` goes between
`installation` and `lineage` to keep the keys sorted. `actors`' value is replaced in place.

### D2. The descriptions

| Label | Named by | Description now | Verdict |
|---|---|---|---|
| `cap:gates` | landing-check | `Points where work waits for a decision from the role that owns it` | gates and their approvers are gone. A landing conflict is settled by anyone, agents included (owner, 2026-12-24) |
| `cap:cues` | landing-check, agent-questions, pauses, question-limits, questions, wait-for | `What a performance waits on: a time, an outside event or a request to a role, from gates and tools` | "from gates" names what's gone |
| `cap:roles` | roles, people | `A theatre's declared roles and the people who hold them, and sending questions and gates to roles` | "gates" names what's gone. The owner wrote it in #613 |
| `cap:actors` | actors, auditions | `Who holds a role: an agent or a person, and how each is defined in config` | kept: it never mentioned approvers |
| `cap:config` | actors, auditions, and others | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` | kept |

Asked of the owner through the coordinator on 2026-12-24 (recommended wording, each at most 100 characters):
- `cap:gates` (92): `The landing check: a flow's work applied all or nothing, or a conflict waiting to be settled`
- `cap:cues` (100): `What a performance waits on: a time, an outside event or a request to a role, from tools or landings`
- `cap:roles` (87): `A theatre's declared roles and the people who hold them, and sending questions to roles`

The owner chose all three as recommended, keeping "a request to a role" in `cap:cues`, and no rename of
`cap:gates` (2026-12-24, through the coordinator).

### D3. `cap:gates` keeps its name

troupe's `landing-check` names `cap:gates`, and renaming it would move the label, its board option and 13 issues, and
need a matching change to troupe's spec. That is a decision of its own for the owner, not this record's.

## Risks / Trade-offs

- **The drift job stays red until this merges**, and, if a description changes, until the apply and the board job
  have run.
- **Another troupe change touches a Purpose before this merges** → task 1.4's `oob.py` run shows it, and the change
  stops rather than recording it.
- **`landing-check`'s Purpose says "waits for a person"**, while anyone may settle a conflict (owner, 2026-12-24). The
  record copies troupe's text exactly, as the check needs. troupe-run/troupe#934 is about the wording,
  and the record changes with it when it lands.
