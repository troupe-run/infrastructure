# Proposal

## Why

Two small mutation-testing wording fixes, bundled from the sweep before 0.8.0 (owner, 2026-12-21):

- **#609.** `docs/mutation-testing.md` says that adding the `mutate` label mutates a pull request's current head, but
  not who may add it. Under the rule that an undocumented route is a gap rather than permission, an agent has to ask
  each time. The owner agreed on 2026-12-19 (troupe#850) that an agent may add `mutate` to its own pull request to
  re-measure it.
- **#381.** #378 (PR #380) made the scheduled mutation run nightly, and replaced only the requirement that set the
  schedule. The mutation-testing spec's other requirements still say "the weekly run", "the previous weekly run's
  tested commit" and "the weekly summary", which now mean the scheduled run (design D7 of
  `2026-11-22-mutation-incremental`). The same stale "weekly" is in the mutation-issue-credentials spec's Purpose, in
  README.md's rows for the run (which also say it runs every Sunday), in three code comments, a comment in
  `tofu/test_quality.tf`, and the `test-quality` label's description. The owner's rule is to fix the whole class
  (2026-12-21, through the orchestrator); the tests' identifiers are a mechanical rename, left to #641.

## What Changes

- `docs/mutation-testing.md`: an agent may add `mutate` to its own pull request when the report from when it was
  marked ready measured an older head. The run takes the label off. A run costs about 35 minutes of a runner and is
  still a report, not a merge gate, so the label is for survivors that need answering before the merge, not a routine
  step after every push.
- mutation-testing spec: each requirement that says "weekly" for the mutation run says "scheduled" instead. "The
  previous weekly run's tested commit" becomes the previous successful scheduled run's tested commit, a dispatch
  included. The Purpose says the run is nightly. No requirement's meaning changes.
- mutation-issue-credentials spec's Purpose: "weekly mutation run" becomes "nightly mutation run".
- README.md: the `mutation.yml` row says nightly at 03:23 UTC, not weekly on Sunday, and the `tofu/test_quality.tf`
  row says nightly.
- Comments: `scripts/mutation_report.py` (two) and `scripts/mutation_run.py` (one) say "the previous scheduled run";
  `tofu/test_quality.tf` says the workflow runs nightly.
- `tofu/labels/kinds.json`: the `test-quality` label's description says "raised by the nightly mutation run".

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mutation-testing`: wording only. "Weekly" becomes "scheduled" in the requirements for the run's concurrency, new
  survivors' attribution, the list of repositories, resource recording, crashed mutants, the memory cap and
  unattributed survivors. The behaviour each one requires is unchanged.

## Impact

- `docs/mutation-testing.md`, `README.md`, and `openspec/specs/mutation-testing/spec.md` and
  `openspec/specs/mutation-issue-credentials/spec.md` (their Purposes are edited directly, since a delta's Purpose
  isn't synced).
- `scripts/mutation_report.py`, `scripts/mutation_run.py`: comments only, no behaviour. Both are delivered files, in
  `mutation_report_files`, which go only to the `guard_targets` that `scripts/mutation.json` lists. Of troupe, website
  and claude-plugins, that's troupe alone, so the plan updates those two files in troupe and in neither of the others.
- `tofu/labels/kinds.json`: every managed repository gets the kind labels, so the plan updates the `test-quality`
  label's description in each of them (troupe, infrastructure, website, .github and claude-plugins).
- `tofu/test_quality.tf`: a comment.
- The auto-merge fixtures that quote the label's old description (`scripts/tests/fixtures/auto_merge/troupe-734.json`,
  `troupe-735.json`) record GitHub's responses at the time, and stay as they are.
- The tests' "weekly" identifiers are #641's. troupe's own copy of the spec wording is troupe#455's.
