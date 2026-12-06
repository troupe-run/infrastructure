# Tasks

## 1. Record the Purposes

- [x] 1.1 Read the `github-source`, `source-protocol` and `sources` Purposes through `scripts/oob.py`'s `purpose()`
      from troupe's `main`, and add them to `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has
      47 entries, its keys are sorted, the entries match #501's quotes, and `git diff` shows only those three added
      lines (troupe `main` 9d88532: 47 entries, sorted, #501's quotes, three lines added)
- [x] 1.2 Check `cap:config`, `cap:plugins` and `cap:protocol` against the Purposes (design D2), and leave them
      unchanged. Verify `git diff tofu/` is empty (empty)
- [x] 1.3 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's. Keep the output for the pull request. Stop and revise the
      change if it reports anything else of this change's (0 behind `origin/main` e008723: "oob: no
      differences")

## 2. Verify

- [x] 2.1 Run `openspec validate s11-purposes --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #501`. Archive the change before marking it ready; no plan runs, since
  `tofu/` doesn't change.
- The owner merges by rebase, through the merge queue.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #501 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #501 with the pull request and the archived change.
