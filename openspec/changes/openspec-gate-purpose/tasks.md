# Tasks

## 1. Record the Purpose and check the description

- [x] 1.1 Read the `openspec-gate` Purpose through `scripts/oob.py`'s `purpose()` from troupe's `main`, and add it to
      `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has 57 entries, its keys keep the file's
      order, the entry matches design's quote, and `git diff` shows only that one added line
      (troupe `main` 72d9d968: 57 entries, sorted, design's quote, one line added)
- [x] 1.2 Check `cap:development` against the Purpose (design D2), and leave it unchanged. Verify `git diff tofu/` is
      empty (empty)
- [x] 1.3 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's. Keep the output for the pull request. Stop and revise the
      change if it reports anything else of this change's (0 behind `origin/main` 19cffd22:
      "oob: no differences", troupe specs and label descriptions included)

## 2. Verify

- [x] 2.1 Run `openspec validate openspec-gate-purpose --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` (with the coordinator's slot) with its output kept in a scratch file, and
      verify every gate passes (all gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #557`. Archive the change before marking it ready, and run the full check
  again after archiving (the size gate measures `openspec/specs`).
- The owner merges by rebase, through the merge queue.
- Check the next `drift (out of band)` run passes (or re-run that job), and tell the coordinator about anything else
  it reports.
- Check #557 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #557 with the pull request and the archived change.
