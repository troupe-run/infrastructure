# Tasks

## 1. Record the Purpose

- [x] 1.1 Read the `value-types` Purpose through `scripts/oob.py`'s `purpose()` from troupe's `main`, and replace its
      entry in `oob/troupe-spec-purposes.json` (design D1). Verify the keys are sorted, the entry matches #510's quote,
      and `git diff` shows only that one changed line (44 entries, sorted, #510's quote, one line changed; read from
      troupe's `main` at 9ec6d67e)
- [x] 1.2 Check the descriptions of `cap:protocol` and `cap:plugins` against the new Purpose (design D2), and leave
      `tofu/labels/troupe.json` unchanged. Verify `git diff tofu/labels/` is empty and `scripts/tests/test_labels.py`
      passes (empty; 24 passed)
- [x] 1.3 Run `uv run scripts/oob.py`. Verify it reports nothing about troupe's specs or Purposes, and keep the output
      for the pull request. Stop and revise the change if it reports anything of this change's (nothing about troupe's specs or Purposes; its
      one difference, the "pull request plan" Actions policy missing on GitHub, is plan-pr-members', for the owner to
      create, "oob: 1 difference(s)")

## 2. Verify

- [x] 2.1 Run `openspec validate value-types-purpose-2 --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #510`. Archive the change before marking it ready.
- The owner merges by rebase, through the merge queue.
- After the merge, check the next `drift (out of band)` run passes (or re-run that job).
- Check #510 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #510 with the pull request and the archived change.
