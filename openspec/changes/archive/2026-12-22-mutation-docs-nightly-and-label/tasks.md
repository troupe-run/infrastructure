# Tasks

## 1. #381: the scheduled run's wording

- [x] 1.1 The delta `specs/mutation-testing/spec.md` modifies each requirement whose text says "weekly" for the run,
  saying "scheduled" instead (design D1). Verify: `openspec validate mutation-docs-nightly-and-label --strict` passes
  (it does: seven requirements).
- [x] 1.2 No reworded requirement changes meaning. Verify: a word diff of each MODIFIED requirement against
  `openspec/specs/mutation-testing/spec.md` shows only the run's name (and "a dispatch included" on the attribution
  requirement) changing, plus line wrapping (checked with `git diff --no-index --word-diff`).
- [x] 1.3 Edit the mutation-testing Purpose ("A weekly run" → "A nightly run") and the mutation-issue-credentials
  Purpose ("weekly mutation run" → "nightly mutation run") in `openspec/specs/` (design D2). Verify: `grep -in weekly`
  on both main specs lists only the requirements the delta modifies, and nothing in the Purposes (none in either
  Purpose).
- [x] 1.4 README.md: the `mutation.yml` row says nightly, at 03:23 UTC, and the `tofu/test_quality.tf` row says nightly.
  Verify: `grep -n -i "weekly\|sunday" README.md` lists no row about mutation testing (none).
- [x] 1.5 Sweep: `grep -rn -i weekly docs openspec/specs README.md` lists nothing about the mutation run once the
  archive syncs the delta (the rest is Dependabot, the dependency report and website's link check, which are weekly).
  Before the archive, every match left is in one of the seven requirements the delta modifies (spec lines 47, 168-183,
  256-263, 296, 359, 414, 452).
- [x] 1.6 Comments: `scripts/mutation_report.py` (two), `scripts/mutation_run.py` (one) and `tofu/test_quality.tf` say
  "scheduled" or "nightly" for the run (design D4). Verify: `grep -n -i weekly` on the four files finds nothing (it
  doesn't, with kinds.json too).
- [x] 1.7 `tofu/labels/kinds.json`: the `test-quality` label says "raised by the nightly mutation run". Verify: the
  labels tests pass in `uv run scripts/check.py`.

## 2. #609: an agent may add `mutate`

- [x] 2.1 `docs/mutation-testing.md`, beside the sentence on the label: an agent may add `mutate` to its own pull
  request when the report from when it was marked ready measured an older head; the run takes the label off; a run costs
  about 35 minutes of a runner and is still a report, not a merge gate, so it's for survivors that need answering before
  the merge, not routine after every push. Verify: the paragraph says each of those (it does).

## 3. Checks

- [x] 3.1 `uv run scripts/check.py` passes, with the slot. Verify: its output (all gates passed at 18cc1680: 5505
  passed, 25 skipped; the labels tests among them).

## Workflow follow-up

- After the archive, run `openspec validate mutation-testing --type spec --strict` on the synced main spec, and the
  sweep grep in 1.5 again.
- The PR's plan shows, in place: `scripts/mutation_report.py` and `scripts/mutation_run.py` updated in troupe and no
  other target (website and claude-plugins don't receive them), and the `test-quality` label's description updated in
  each managed repository. Nothing else. Checked against the posted plan; the PR body names this.
