# Tasks

## 1. Record the Purpose

- [ ] 1.1 Add `step-visits` to `oob/troupe-spec-purposes.json` from `purpose()`'s output for troupe's `main` (design
      D1). Verify that the file has 72 entries, that its keys stay sorted, that the entry matches the design's quote,
      and that `git diff` shows only that entry added
- [ ] 1.2 Fast-forward onto `origin/main` and run `spec_labels()` and `stale_descriptions()` on every spec on troupe's
      `main` against this branch's files. Verify that neither reports anything
- [ ] 1.3 Check `cap:flows` and `cap:performance` against the Purpose (design D2). Verify that `git diff tofu/` is
      empty

## 2. Verify

- [ ] 2.1 Run `openspec validate spec-purposes-step-visits --strict` and verify that it passes
- [ ] 2.2 Run `uv run scripts/check.py`, with the coordinator's slot. Verify that every gate passes

## Workflow follow-up

- Open the draft pull request with `Closes #676`, naming the expected plan: no changes. Archive the change before
  marking it ready, so the owner is asked to approve a plan once, for the final head.
- Once the plan has run, read its comment. Verify that it shows no changes.
- The owner merges by rebase, through the merge queue.
- Check that the next `drift (out of band)` run reports nothing about troupe's specs (or re-run that job), and tell the
  coordinator about anything else it reports.
- Check that #676 is closed and that its card on the troupe roadmap board says Done. Fix either if not.
- Comment on #676 with the pull request and the archived change.
