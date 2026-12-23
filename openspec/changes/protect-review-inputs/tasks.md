# Tasks

## 1. Protect what steers the review

- [ ] 1.1 Add tests that fail first. In `scripts/tests/test_auto_merge_config.py`: for each of the four repositories,
  `.gitattributes` and a nested `src/.gitattributes` are protected, and every path in the review workflow's
  `RESTORED` is protected both as `p` and as `p/x` (design D3, D4). In `scripts/tests/test_auto_merge.py`'s
  `test_a_protected_change_isnt_queued`, add `.gitattributes`, `packages/troupe/.gitattributes`, `CLAUDE.md`, an added
  `.ripgreprc` and an added `.mcp.json`. Verify that `uv run pytest scripts/tests/test_auto_merge_config.py
  scripts/tests/test_auto_merge.py` fails on exactly the new cases.
- [ ] 1.2 Add the entries to `auto-merge.toml`'s `[defaults] protected`, with a comment giving the reason and #603.
  Verify that the tests from 1.1 pass and that `test_the_committed_config_unprotects_only_infrastructures_six_entries`
  and the protected-scripts tests still pass.
- [ ] 1.3 Name what steers the review in `docs/pull-requests.md`'s "Auto-merge" protected list, and update
  `docs/protected-scripts.md`'s `generated_files.py` row so `.gitattributes` reads as protected. Verify with
  `uv run pytest scripts/tests/test_guard_docs.py scripts/tests/test_auto_merge_protected_scripts.py`.

## 2. Integration

- [ ] 2.1 Run the full `uv run scripts/check.py` (with the slot) and `openspec validate protect-review-inputs --strict`.
  Both pass.
- [ ] 2.2 The PR body names the expected plan, no changes (no resource reads `auto-merge.toml`). Verify with
  `grep -rn "auto-merge.toml" tofu/*.tf`, which shows that no `.tf` file reads it.

## Workflow follow-up

- Archive once the review is clean, amended into the last commit, and run
  `openspec validate auto-merge-protected --type spec --strict` on the synced main spec.
- Check the PR's CI plan shows no changes.
- After the merge, confirm #603 is closed and its card says Done.
