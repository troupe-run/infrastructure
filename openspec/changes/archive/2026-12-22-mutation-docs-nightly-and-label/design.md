# Design

## Context

See proposal.md for why. `.github/workflows/mutation.yml` runs on the cron `23 3 * * *` and on `workflow_dispatch`.
Its "previous run's tested commit" step takes the latest successful run of `mutation.yml` (`gh run list -w mutation.yml
-s success -L 1`), whatever started it, so a dispatch counts. The mutation-testing spec already calls this workflow's
runs "the scheduled run" in its other requirements ("The scheduled run resumes from the last run's state", "A scheduled
run re-tests the results its changed tests could change"), and `docs/mutation-testing.md` already says "Nightly".

## Goals / Non-Goals

**Goals:** the specs and README use the same name for the run as the rest of the spec, and the docs say who may add
`mutate`.

**Non-Goals:** changing what any requirement requires, the workflow, its schedule, or the label's behaviour (the
requirement "The mutate label asks for a fresh mutation run" stays as it is). troupe's copy is troupe#455's.

## Decisions

### D1. "Scheduled", not "nightly", in requirements

A requirement says "the scheduled run", the term the spec already uses, because the run it means includes a dispatch
of the same workflow, which isn't nightly. "Nightly" is kept for the Purposes and README, which describe the
schedule. The attribution requirement says "the previous successful scheduled run's tested commit, a dispatch
included", which is what the workflow reads (Context). Rejected: "nightly run" throughout, which would read as
excluding a dispatch and so change the attribution requirement's meaning.

### D2. Purposes are edited in the main specs

OpenSpec ignores a delta's Purpose for an existing spec, so the mutation-testing and mutation-issue-credentials
Purposes are edited directly in `openspec/specs/`, as earlier wording changes did (e.g. `2026-12-16-split-spec-purposes`).
mutation-issue-credentials has no requirement that says "weekly", so it gets no delta.

### D3. #609 goes in docs/mutation-testing.md alone

The development workflow's "Mutation testing" section only points to `docs/mutation-testing.md`, and says nothing of
who does what, so the permission is added beside the sentence that describes the label. No requirement changes: the
spec already says adding the label mutates the head, and who may add a label isn't specified there.

### D4. The whole class, except the tests' names

The owner's rule is to fix the whole class: the code comments, `tofu/test_quality.tf`'s comment and the `test-quality`
label's description are reworded here. The code has no "weekly" mode, key or function (the budget keys are
`budget_minutes` and `pr_budget_minutes`), so what's left is the tests' identifiers (`WEEKLY`, `weekly()`, test names),
a mechanical rename across five test files that #641 takes. The recorded auto-merge fixtures quote the old label
description as GitHub returned it, and stay.

## Migration Plan

The plan updates two delivered files in troupe (`scripts/mutation_report.py`, `scripts/mutation_run.py`; website and
claude-plugins don't receive them) and the `test-quality` label in every managed repository, all in place. The
delivery needs troupe's delivery preview to pass and CI green on all three OSes, as any delivery does. Rolling back is
reverting the commit, which the next plan delivers the same way.

## Risks / Trade-offs

- [A reworded requirement quietly changes meaning] → each MODIFIED requirement differs from the main spec only in the
  words for the run (a word diff of the delta against the main spec, task 1.2), and the requirements stay under 500
  characters.
