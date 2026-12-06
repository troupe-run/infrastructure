# Design

## Context

See proposal.md for why. The approach is pauses-tools-purpose's (2026-12-06): Purposes read straight from troupe's
`main`, since troupe#677 has merged, and each label the specs name checked against them.

Evidence read on 2026-12-06:

| | |
|---|---|
| troupe#677 | merged 2026-12-06; troupe's `main` at 9d88532 |
| `github-source`'s Capability line | `` `cap:plugins` `` |
| `source-protocol`'s Capability line | `` `cap:protocol`, `cap:plugins` `` |
| `sources`' Capability line | `` `cap:config`, `cap:plugins` `` |
| `oob/troupe-spec-purposes.json` | 44 entries, sorted, none of the three |
| `tofu/labels/troupe.json` | 36 labels |
| `uv run scripts/oob.py` on this branch's base | the three specs unrecorded, and nothing else ("oob: 3 difference(s)") |

The Purposes, through `purpose()`, matching #501's quotes and the S11 worker's:

> **github-source**: troupe's GitHub source: a plugin built on the plugin SDK alone that reports pull request
> transitions over the source contract. It covers what each transition means on GitHub, how it finds the repository,
> and how it talks to GitHub's API and its credential.

> **source-protocol**: The signal source contract: how troupe asks a source that watches an outside system whether
> something has happened, such as a pull request merging. It covers the handshake, the check, the shared transitions
> and event shapes that sources for different hosts share, the contract's errors, troupe's side of the conversation,
> and the conformance suite any source can be checked against.

> **sources**: Signal sources as config: the `sources` kind, troupe's built-in GitHub source, how a theatre overrides
> it field by field, how a source's credential is found from a reference without ever being stored, how the default
> repository is found, and refusing a source troupe doesn't know.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once this merges.
- Each label the three specs name has a description checked against their Purposes.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the three specs don't name.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is read through `purpose()` from `openspec/specs/<spec>/spec.md` on troupe's `main`, not copied from #501
or this design, so the record is exactly what the check compares against. `github-source` goes between `gates` and
`identity`, `source-protocol` between `settings` and `stages`, and `sources` after it, keeping the keys sorted.

### D2. The descriptions stay as they are

| Label | Named by | Description | Why it still covers them |
|---|---|---|---|
| `cap:config` | sources | `A theatre's config, every kind, as events with lineage, merged across branches, projected to files` | `sources` is one more kind; #498 stopped listing kinds for exactly this |
| `cap:plugins` | all three | `Ports, transports, the plugin SDK, and how plugins are declared, acquired and trusted` | a source is a plugin built on the plugin SDK, reached over a transport |
| `cap:protocol` | source-protocol | `Strict, language-neutral JSON Schema contracts in protocol/ and each plugin, for every surface` | the source contract is one more published, strict contract |

The owner had already decided `cap:plugins` and `cap:protocol` stay as they are, and #498 reworded `cap:config` so
it no longer lists the kinds (#501's body; owner, 2026-12-06). Read against the merged text, nothing in the three
Purposes falls outside these, so no label changes and there is nothing to put to the owner.

## Risks / Trade-offs

- **The drift job stays red until this merges.** That window is accepted (owner, 2026-10-30), since troupe merges
  first so the record can be read from its `main`.
- **Another troupe change touches a spec's Purpose before this merges** → task 1.3's `oob.py` run shows it, and the
  change stops rather than recording it.
