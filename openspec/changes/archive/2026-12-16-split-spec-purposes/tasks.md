# Tasks

## 1. Record the Purposes against troupe#797's branch

- [x] 1.1 Read the fifteen Purposes through `scripts/oob.py`'s `purpose()` as design D1 says, from troupe#797's head,
      and write them to `oob/troupe-spec-purposes.json`: twelve added in sorted order and `cli`, `quality-check` and
      `claude-code-runner` replaced. Verify the file has 69 entries, its keys are sorted, each of the fifteen equals
      #772's worker's text, and `git diff` changes no other entry (troupe#797 head 0e2d231d: 69 entries, sorted, all
      fifteen equal #772's worker's text, 15 lines added and 3 removed)
- [x] 1.2 Run `oob.py`'s own `spec_labels()` and `stale_descriptions()` on troupe's `main` specs with troupe#797's
      fifteen in place (design D1), against this branch's `oob/` and `tofu/`. Verify both report nothing
      (troupe `main` c3903ad7, 57 specs plus 12 new, 69 documents: nothing reported; with `origin/main`'s record the
      same run reports exactly the fifteen, 12 unrecorded and 3 changed)
- [x] 1.3 Check the nine labels the fifteen specs name against their Purposes (design D2) and leave them unchanged.
      Verify `git diff origin/main -- tofu/` is empty (empty; all nine kept)

## 2. Re-check against troupe's main once troupe#797 has merged

- [x] 2.1 After troupe#797 merges, rebase onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing
      about troupe's specs or Purposes; correct any entry it reports from troupe's `main` (design D1) and run it again.
      Keep the output for the pull request (troupe#797 merged as f8187d25; troupe `main` there has 69 specs; rebased
      onto 7a481491; "oob: no differences", troupe specs and troupe label descriptions included; no entry corrected)

## 3. Verify

- [x] 3.1 Run `openspec validate split-spec-purposes --strict` and verify it passes (valid)
- [x] 3.2 Run `uv run scripts/check.py` (with the coordinator's slot) with its output kept in a scratch file, and
      verify every gate passes (all gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #573`. Archive the change and re-run the full check before marking it
  ready, and mark it ready only once troupe#797 has merged and task 2.1 has run. `tofu/` doesn't change, so there's no
  plan to approve.
- The owner merges by rebase, through the merge queue.
- Check the next `drift (out of band)` run passes (or re-run that job), and tell the coordinator about anything else
  it reports.
- Check #573 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #573 with the pull request and the archived change.
