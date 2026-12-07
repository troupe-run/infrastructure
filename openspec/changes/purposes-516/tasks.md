# Tasks

## 1. Record the Purposes

- [ ] 1.1 Read the `actors`, `auditions`, `config`, `config-commands`, `run-runtime` and `step-references` Purposes
      through `scripts/oob.py`'s `purpose()` from troupe's `main`, add the five new ones to
      `oob/troupe-spec-purposes.json` and replace `config`'s (design D1). Verify the file has 52 entries, its keys are
      sorted, and `git diff` shows only those five added lines and `config`'s changed one
- [ ] 1.2 Check `cap:actors`, `cap:actor-runners`, `cap:cli`, `cap:config`, `cap:flows` and `cap:runs` against the
      Purposes (design D2), and leave them unchanged. Verify `git diff tofu/` is empty
- [ ] 1.3 Fast-forward onto `origin/main`, check whether troupe#687 has merged, and run `uv run scripts/oob.py`.
      Verify it reports nothing about troupe's specs or Purposes, and nothing else of this change's. Keep the output
      for the pull request. If it reports `questions` because troupe#687 merged, record that too and close #515 with
      this change; stop and revise the change if it reports anything else of this change's

## 2. Verify

- [ ] 2.1 Run `openspec validate purposes-516 --strict` and verify it passes
- [ ] 2.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes

## Workflow follow-up

- Open the draft pull request with `Closes #516`, and mention #515 only as staying open (unless 1.3 added it). Archive
  the change before marking it ready; no plan runs, since `tofu/` doesn't change.
- The owner merges by rebase, through the merge queue.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #516 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #516 with the pull request and the archived change.
