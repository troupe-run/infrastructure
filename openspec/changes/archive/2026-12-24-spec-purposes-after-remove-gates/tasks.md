# Tasks

## 1. Record the Purposes and the descriptions

- [x] 1.1 Read the `actors` and `landing-check` Purposes through `scripts/oob.py`'s `purpose()` from troupe's `main`,
      and update `oob/troupe-spec-purposes.json` where design D1 says: remove `gates`, add `landing-check`, replace
      `actors`. Verify that the file has 71 entries, that its keys stay sorted, that the entries match the design's
      quotes, and that `git diff` shows only those three entries changed (troupe `main` 19fff414: 71 entries,
      sorted, matching the design's quotes; `gates` removed, `landing-check` added, `actors` replaced)
- [x] 1.2 Re-read every spec on troupe's `main` through `purpose()` and compare each with its record. Verify that none
      differs (71 specs, none differs)
- [x] 1.3 Apply the owner's answers on `cap:gates`, `cap:cues` and `cap:roles` (design D2) to
      `tofu/labels/troupe.json`, and record them in design D2. Verify that the file still holds the same number of
      labels, that `git diff tofu/labels/` shows only what the owner chose, that any new description is at most 100
      characters, and that `scripts/tests/test_labels.py` passes (owner: all three as recommended; 36 labels, only
      those three changed, at 92, 100 and 87 characters; 26 passed)
- [x] 1.4 Check `cap:actors` and `cap:config` against `actors`' new Purpose (design D2) and leave them unchanged.
      Verify that `git diff tofu/labels/` doesn't change them (unchanged)
- [x] 1.5 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Keep the output for the pull request.
      Verify that it reports nothing about troupe's specs or Purposes. The only other things of this change's it may
      report are the board's options for any label that 1.3 reworded. If it reports anything else of this change's,
      stop and revise the change (0 behind `origin/main` 471cf2cd, troupe `main` 4e49268a: only the board's `gates`,
      `cues` and `roles` options, "oob: 3 difference(s)")

## 2. Verify

- [x] 2.1 Run `openspec validate spec-purposes-after-remove-gates --strict` and verify that it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py`, with the coordinator's slot, keeping its output in a scratch file. Verify that
      every gate passes (the commit hook's full check on d38f1b35: all gates passed, size included, 238s)

## Workflow follow-up

- Open the draft pull request with `Closes #660`. It says that the record's drift check exists (the `oob` job) and
  names #661, the gap it leaves when a spec is removed. Archive the change before marking it ready, so that the owner
  is asked to approve a plan once, for the final head (if 1.3 changed `tofu/`).
- If `tofu/` changed: once the owner approves the plan run, read its plan comment. Verify that it shows only the
  chosen descriptions updated in place on troupe-run/troupe's `github_issue_labels`, and nothing else of this
  change's.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner approves the `apply` job. Check that `board descriptions (main)`
  succeeded.
- Check that the next `drift (out of band)` run passes (or re-run that job), and tell the coordinator about anything
  else it reports.
- Check that #660 is closed and that its card on the troupe roadmap board says Done. Fix either if not.
- Comment on #660 with the pull request and the archived change.
