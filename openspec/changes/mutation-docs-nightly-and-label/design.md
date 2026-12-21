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

## Risks / Trade-offs

- [A reworded requirement quietly changes meaning] → each MODIFIED requirement differs from the main spec only in the
  words for the run (a word diff of the delta against the main spec, task 1.2), and the requirements stay under 500
  characters.
