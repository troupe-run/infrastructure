# Tasks

## 1. Record the Purposes and the descriptions

- [x] 1.1 Read the `people` and `roles` Purposes through `scripts/oob.py`'s `purpose()` from troupe's `main`, and add
      them to `oob/troupe-spec-purposes.json` where design D1 says. Verify that the file has 71 entries, that its keys
      stay sorted, that the entries match the design's quotes, and that `git diff` shows only those two lines added
      (troupe `main` 439ef51d: 71 entries, sorted, matching the design's quotes, two lines added)
- [x] 1.2 Apply the owner's answers on `cap:roles` and `cap:identity` (design D2) to `tofu/labels/troupe.json`, and
      record them in design D2. Verify that the file still holds 36 labels, that `git diff tofu/labels/` shows only
      what the owner chose, that any new description is at most 100 characters, and that `scripts/tests/test_labels.py`
      passes (owner: `cap:roles` option A, `cap:identity` kept; 36 labels, only `cap:roles` changed, 97 characters,
      26 passed)
- [x] 1.3 Check `cap:config` against the Purposes (design D2) and leave it unchanged. Verify that `git diff tofu/labels/`
      doesn't change it (unchanged)
- [x] 1.4 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Keep the output for the pull request.
      Verify that it reports nothing about troupe's specs or Purposes. The only other things of this change's it may
      report are the board's options for any label that 1.2 reworded. If it reports anything else of this change's,
      stop and revise the change (0 behind `origin/main` 7b77a82f, troupe `main` d66caff4: only the board's `roles`
      option, "oob: 1 difference(s)")

## 2. Verify

- [x] 2.1 Run `openspec validate roles-people-purposes --strict` and verify that it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py`, with the coordinator's slot, keeping its output in a scratch file. Verify that
      every gate passes (all gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #613`. Archive the change before marking it ready, so that the owner is
  asked to approve a plan once, for the final head (if 1.2 changed `tofu/`).
- If `tofu/` changed: once the owner approves the plan run, read its plan comment. Verify that it shows only the
  chosen descriptions updated in place on troupe-run/troupe's `github_issue_labels`, and nothing else of this
  change's.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner approves the `apply` job. Check that `board descriptions (main)`
  succeeded.
- Check that the next `drift (out of band)` run passes (or re-run that job), and tell the coordinator about anything
  else it reports.
- Check that #613 is closed and that its card on the troupe roadmap board says Done. Fix either if not.
- Comment on #613 with the pull request and the archived change.
