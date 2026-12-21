# Tasks

## 1. #381: the scheduled run's wording

- [ ] 1.1 The delta `specs/mutation-testing/spec.md` modifies each requirement whose text says "weekly" for the run,
  saying "scheduled" instead (design D1). Verify: `openspec validate mutation-docs-nightly-and-label --strict` passes.
- [ ] 1.2 No reworded requirement changes meaning. Verify: a word diff of each MODIFIED requirement against
  `openspec/specs/mutation-testing/spec.md` shows only the run's name (and "a dispatch included" on the attribution
  requirement) changing, plus line wrapping.
- [ ] 1.3 Edit the mutation-testing Purpose ("A weekly run" → "A nightly run") and the mutation-issue-credentials
  Purpose ("weekly mutation run" → "nightly mutation run") in `openspec/specs/` (design D2). Verify: `grep -in weekly`
  on both main specs lists only the requirements the delta modifies, and nothing in the Purposes.
- [ ] 1.4 README.md: the `mutation.yml` row says nightly, at 03:23 UTC, and the `tofu/test_quality.tf` row says
  nightly. Verify: `grep -n -i "weekly\|sunday" README.md` lists no row about mutation testing.
- [ ] 1.5 Sweep: `grep -rn -i weekly docs openspec/specs README.md` lists nothing about the mutation run once the
  archive syncs the delta (the rest is Dependabot, the dependency report and website's link check, which are weekly).

## 2. #609: an agent may add `mutate`

- [ ] 2.1 `docs/mutation-testing.md`, beside the sentence on the label: an agent may add `mutate` to its own pull
  request when the report from when it was marked ready measured an older head; the run takes the label off; a run
  costs about 35 minutes of a runner and is still a report, not a merge gate, so it's for survivors that need
  answering before the merge, not routine after every push. Verify: the paragraph says each of those.

## 3. Checks

- [ ] 3.1 `uv run scripts/check.py` passes, with the slot. Verify: its output.

## Workflow follow-up

- After the archive, run `openspec validate mutation-testing --type spec --strict` on the synced main spec, and the
  sweep grep in 1.5 again.
- The PR's plan shows no changes.
