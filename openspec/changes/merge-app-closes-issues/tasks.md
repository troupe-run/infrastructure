# Tasks

## 1. The declaration and the token

- [x] 1.1 In `scripts/tests/test_auto_merge_workflow.py`, pin `permission-issues: write` in
      `test_the_merge_app_is_declared_with_the_probed_permissions`. Add a test named for the spec scenario: one that
      fails when the declaration gives the merge App "Issues: read", so the auto-merged pull request couldn't close
      its issues. Verify both fail on the unchanged declaration and workflow (2 failed, 17 passed: each saw `read`).
- [x] 1.2 Set `troupe-run-merge`'s `issues` to `write` in `oob/app-installations.json`, and `permission-issues: write`
      in `.github/workflows/auto-merge.yml`, with the comment saying why (the queue merges as the App; design D1, D2).
      Verify `test_auto_merge_workflow.py` and the `oob` scope's tests pass (`uv run scripts/check.py --scope oob`: 19 passed for the workflow test, all gates passed).

## 2. The docs

- [x] 2.1 `oob/README.md`, "The merge App (set up by hand)": add Issues "read and write" to the creation steps and to
      what its token does (the README is 145 bytes under its size limit, so the owner's steps and their order stay in
      design D2 and the pull request's description). `docs/pull-requests.md`,
      Auto-merge: a pull request the App queues closes the issues it names, as one the owner queues does. Verify with
      `grep -n "Issues" oob/README.md docs/pull-requests.md` (lines 457 and 472 of the README; line 160 of
      pull-requests.md) and the full check.

## 3. Before ready

- [x] 3.1 Rebase onto the latest `main` and run the full check (`uv run scripts/check.py`), size gates included.
      Verify it passes, then validate the change strictly (`openspec validate merge-app-closes-issues --strict`). (Done on
      b90fb686: all gates passed, the change is valid. `oob/README.md` is 49,003 bytes against its 49,152 limit.)

## Workflow follow-up

- The owner changes the App's Issues permission to "Read and write" and accepts it on the installation **before**
  queueing this pull request (design D2). Check with
  `gh api orgs/troupe-run/installations --jq '.installations[]|select(.app_slug=="troupe-run-merge").permissions.issues'`.
  Done 2026-12-10: the owner changed and accepted it, and the check prints `write`.
- Archive on the branch before the merge.
- After the merge: the oob job on `main` reports no difference for the App. The next pull request auto-merge queues
  with `Closes #n` shows its issue's `ClosedEvent.closer` as that pull request (design D3). #550 closes on this pull
  request's merge (`pr-closes-issue` needs a closing reference), and the result is posted on it afterwards. If the
  check fails, option B is a new issue that names #550, not a reopen.
