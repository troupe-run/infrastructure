# Tasks

## 1. Record the Purpose

- [x] 1.1 Read the `step-tools` Purpose through `scripts/oob.py`'s `purpose()` from troupe's `main`, and add it to
      `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has 54 entries, its keys are sorted, and
      `git diff` shows only that one added line (troupe `main` f8f31eec: 54 entries, sorted, one line added)
- [x] 1.2 Check `cap:actor-runners`, `cap:flows` and `cap:plugins` against the Purpose (design D2), and leave them
      unchanged. Verify `git diff tofu/` is empty (empty)
- [x] 1.3 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's. Keep the output for the pull request. Stop and revise the
      change if it reports anything else of this change's (0 behind `origin/main` fc5a300c: "oob: no
      differences")

## 2. Verify

- [x] 2.1 Run `openspec validate step-tools-purpose --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #543`. Archive the change before marking it ready; no plan runs, since
  `tofu/` doesn't change.
- The owner merges by rebase, through the merge queue.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #543 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #543 with the pull request and the archived change.
