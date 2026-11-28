# Proposal

## Why

Since #428 every `auto-merge.yml` run fails: the token can't read `AUTO_MERGE` (403 in all three repositories, run
46149178392), so auto-merge does nothing anywhere though the switch is `on`. #428 dropped
`permission-actions-variables: read` because #363 read the runner's "Unexpected input" warning as "ignored". It isn't:
`create-github-app-token` builds the token's permissions from every `INPUT_PERMISSION-*` environment variable,
declared input or not (`lib/get-permissions-from-inputs.js` at the pinned 64ab729). Issue #429.

## What Changes

- The token step asks for `permission-actions-variables: read` again, with a comment saying the warning is expected
  and the input is read anyway, citing the action's source.
- The workflow test maps every declared permission to an input again, skipping only `metadata`, so dropping the line
  fails it, with the reason in the test.
- A requirement that the token asks for every permission the App is declared with, Variables read included.

## Capabilities

### New Capabilities

### Modified Capabilities
- `auto-merge`: an added requirement that the evaluator's token asks for each declared permission, so it can read each
  repository's switch.

## Impact

- `.github/workflows/auto-merge.yml`, `scripts/tests/test_auto_merge_workflow.py`. No `tofu/` change, so no plan.
- After the merge, the next run reads `on` in all three and queues what qualifies.
- #363's record is corrected with a comment. Closes #429.
