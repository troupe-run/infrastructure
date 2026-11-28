## 1. The token

- [ ] 1.1 Put the mapping back in `scripts/tests/test_auto_merge_workflow.py` (skip only `metadata`, with the reason, and `permission-actions-variables` in the expected list); see it fail while the input is missing
- [ ] 1.2 Restore `permission-actions-variables: read` in `.github/workflows/auto-merge.yml`, with a comment citing `lib/get-permissions-from-inputs.js`; the test passes
- [ ] 1.3 `uv run scripts/check.py` passes

## Workflow follow-up

- Comment on #363 that its premise was wrong and the line is back.
- Open the draft pull request with `Closes #429`. Archive before marking it ready.
- After the merge, the next `auto-merge.yml` run reads `on` in all three repositories, with verdicts and no `error`.
