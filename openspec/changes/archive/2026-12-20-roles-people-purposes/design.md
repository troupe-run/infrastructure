# Design

## Context

See proposal.md for why. The approach is wait-for-run-limits-purposes' (2026-12-13). The Purposes are read straight
from troupe's `main`, since the troupe pull requests have merged. A label whose description no longer covers its
specs is reworded, and the owner chooses the words.

Evidence read on 2026-12-20:

| | |
|---|---|
| troupe#850, troupe#857 | merged 2026-12-19 as 3be7ad56 and 0dc67932. troupe#856, #858 and #859 have merged too. troupe's `main` is at 439ef51d |
| `roles`' Capability line | `` `cap:roles`, `cap:config` `` |
| `people`'s Capability line | `` `cap:identity`, `cap:roles`, `cap:config` `` |
| Specs naming `cap:roles` | `roles` and `people` only |
| Specs naming `cap:identity` | `identity` and `people` |
| `oob/troupe-spec-purposes.json` | 69 entries, sorted, with no `people` or `roles` |
| `tofu/labels/troupe.json` | 36 labels, `cap:roles` among them |
| `uv run scripts/oob.py` on this branch's base (fd0ec161) | reports `people` and `roles` as unrecorded, and nothing else ("oob: 2 difference(s)"). The Purposes of `actors`, `agent-questions`, `gates` and `config-renames` match their records |

The Purposes, without the Capability line:

> **roles**: Declares a theatre's roles in config, each with a description of what it's for in this theatre, keeps
> `director` built in and `troupe` reserved, and gives every other kind one set of declared roles to check a role's
> name against.

> **people**: Declares the theatre's people in config, each by a handle, with the emails that are them and the roles
> they hold, and gives the rest of troupe one lookup from an identity to the person it is.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the two specs name has its description checked against their Purposes.

**Non-Goals:**
- Any other Purpose entry, or any label the two specs don't name.

## Decisions

### D1. The record is the specs' own text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from this
design, so the record is exactly what the check compares against. To keep the file's keys sorted, `people` goes
between `pauses` and `performances`, and `roles` between `releases` and `run-limits`.

### D2. The descriptions

| Label | Named by | Description now | Verdict |
|---|---|---|---|
| `cap:roles` | roles, people | `Jobs in a process, such as reviewer; who holds each, and routing work to roles` | written from the glossary and troupe#15 before either spec existed. It doesn't say that roles are declared in config, or mention the people who hold them |
| `cap:identity` | identity, people | `Working out who is acting through a chain of sources, and refusing when nobody can be named` | `people` adds a lookup from an identity to the person it is, which is arguably part of working out who is acting |
| `cap:config` | roles, people | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` | kept: "every kind" covers roles and people |

Asked of the owner through the coordinator on 2026-12-20:
- `cap:roles`. A, recommended: `A theatre's declared roles and the people who hold them, and sending questions and
  gates to roles` (97 characters). It keeps the routing that troupe#845 and troupe#846 label `cap:roles`. B: keep it.
- `cap:identity`. A, recommended: keep it. B: `Working out who is acting and which person that is, through a chain
  of sources, or refusing to guess` (100 characters).

The owner chose option A for `cap:roles` and kept `cap:identity` and `cap:config` as they are (2026-12-20, through
the coordinator).

### D3. No `cap:people` label

The label scheme gives a spec the labels its `Capability:` line names, not a label for each spec (`oob/README.md`,
the derived `tofu/labels/troupe.json` row). `people` names three labels that are already declared, so a `cap:people`
label would be one that no spec names.

## Risks / Trade-offs

- **The drift job stays red until this merges**, and, if a description changes, until the apply and the board job
  have run. The owner accepted that window on 2026-10-30: troupe merges first so the record can be read from its
  `main`.
- **Another troupe change touches a Purpose before this merges** → task 1.4's `oob.py` run shows it, and the change
  stops rather than recording it.
