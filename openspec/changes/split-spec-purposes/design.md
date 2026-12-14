# Design

## Context

See proposal.md for why. The approach is wait-for-run-limits-purposes' (2026-12-13), with one difference: this
change is written before troupe#797 merges, so the Purposes are first read from its branch, then read again from
troupe's `main` once it has merged, before the pull request is marked ready.

Evidence read on 2026-12-14:

| | |
|---|---|
| troupe#797 | open (draft), head 0e2d231d, branch `split-near-limit-specs` |
| troupe's `main` | c3903ad7, 57 specs |
| `oob/troupe-spec-purposes.json` | 57 entries, sorted |
| `tofu/labels/troupe.json` | 36 labels |
| troupe#797's Purposes | the twelve new specs' `## Purpose` sections in `openspec/changes/split-near-limit-specs/specs/<spec>/spec.md`; the three rewritten ones in its design D5, since its delta specs for `cli`, `quality-check` and `claude-code-runner` carry no Purpose and its archive commit edits them in the main specs |

troupe#772's worker collected the fifteen Purposes, whitespace collapsed. Read through `purpose()` from troupe#797's
head, every one matches that text exactly.

## Goals / Non-Goals

**Goals:**
- `oob.py` reports nothing about troupe's specs once troupe#797 and this have merged.
- Each label the fifteen specs name has a description checked against their Purposes.

**Non-Goals:**
- Making the drift job tolerate an unrecorded spec.
- Any other Purpose entry, or any label the fifteen specs don't name.

## Decisions

### D1. The record is the specs' text, read through `purpose()`

Each entry is what `purpose()` returns for the spec's `spec.md`, not text copied from this design, so the record is
exactly what the check compares against. Until troupe#797 merges that is its branch: the new specs' files, and for the
three rewritten Purposes, `cli`'s, `quality-check`'s and `claude-code-runner`'s `spec.md` from troupe's `main` with
the `## Purpose` paragraph after the Capability line replaced by troupe#797's D5 text. After it merges it's troupe's
`main`, and any difference there is corrected before the pull request is marked ready. New keys go in the file's
sorted order.

### D2. The descriptions

| Label | Named by | Description now | Verdict |
|---|---|---|---|
| `cap:cli` | cli, cli-errors, init, status-and-logs, question-limits, agent-questions | `The troupe command line: a thin client over the core, with its flags, output and exit codes` | kept: names the flags (cli), the exit codes (cli-errors), and the commands init, status, logs and answer are part of the command line |
| `cap:theatre` | init | `A project troupe serves: a directory with troupe config, addressed by id` | kept: `troupe init` makes a theatre |
| `cap:runs` | status-and-logs | `Recording each run of an actor with lineage, and reading runs back: status, logs, follow` | kept: names status, logs and follow |
| `cap:development` | quality-check, check-scopes, ci-legs | `How troupe itself is built, tested, released and installed: the check, flaky tests, Python versions` | kept: scopes and CI legs are how the check runs |
| `cap:actor-runners` | claude-code-runner, claude-code-events, claude-code-effects, claude-code-pausing, anthropic-runner-service, anthropic-runner-failures, agent-questions | `Running an actor through a runner: launch, limits, cancel, its tool calls, and one trusted outcome` | kept: each is a runner's part of what the label names |
| `cap:effects` | claude-code-effects | `What an actor may touch, declared in config, applied by its runner, audited, and enforced by a stage` | kept: "applied by its runner" is the spec |
| `cap:performance` | claude-code-pausing | `One run of a process: starting, following, pausing, resuming and ending a performance` | kept: names pausing and resuming |
| `cap:cues` | question-limits, agent-questions | `What a performance waits on: a time, an outside event or a request to a role, from gates and tools` | kept: a question is a request to a role, with its time limit |
| `cap:escalation` | question-limits, agent-questions | `How an agent gets a decision: research first, then a brief to the role that owns it` | kept: an agent's question is the brief to the role |

Every label each spec names is declared, and troupe#797 (its D5) also expects no description to change. The specs
were already covered by these labels as parts of the five they split from, whose Capability lines name the same set.

## Risks / Trade-offs

- **The drift job stays red between troupe#797's merge and this one's.** That window is accepted (owner,
  2026-10-30), since troupe merges first.
- **troupe#797 changes a Purpose after this is written, or another troupe change does** → task 2.1 reads them again
  from troupe's `main` after troupe#797 merges, and the entry is corrected before ready.
