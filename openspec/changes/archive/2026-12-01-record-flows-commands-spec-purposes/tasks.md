# Tasks

## 1. Record the Purposes and the description

- [x] 1.1 Read the `commands`, `flows` and `performances` Purposes through `scripts/oob.py`'s `purpose()` from troupe's
      `main`, and record them in `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has 41 entries,
      its keys are sorted, the entries match design's quotes, and `git diff` shows only two added lines and
      `performances`' changed one (troupe `main` 3876e20: 41 entries,
      sorted, the design's quotes, two lines added and one changed)
- [x] 1.2 Set `cap:config`'s description in `tofu/labels/troupe.json` to design D2's text (the owner's choice, A).
      Verify the file still holds 36 labels, `git diff tofu/labels/` shows only that description,
      it is at most 100 characters, and `scripts/tests/test_labels.py` passes (36 labels, one description
      changed, 97 characters, 24 passed)
- [x] 1.3 Check the other labels the three specs name against their Purposes (design D2), and leave them unchanged.
      Verify `git diff tofu/labels/` changes no other label (only `cap:config`)
- [x] 1.4 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's but the board's `config` option if its description
      changed (design D3). Keep the output for the pull request. Stop and revise the change if it reports anything
      else (0 behind `origin/main` d42a025: exactly the board's `config` option, "oob: 1 difference(s)")

## 2. Verify

- [x] 2.1 If `tofu/` changed: once the owner approves the pull request's first `plan-pr` run, read its plan comment and
      verify it shows only `cap:config`'s description updated in place on troupe-run/troupe's `github_issue_labels`,
      and nothing else of this change's (name anything `main` has pending separately). Tick this in the same push as
      the archive (plan for 52ff042,
      run 46624013735: 0 to add, 1 to change, 0 to destroy: troupe's `github_issue_labels`, updated in place, with
      only `cap:config`'s description different. Nothing pending from `main`)
- [x] 2.2 Run `openspec validate record-flows-commands-spec-purposes --strict` and verify it passes (valid)
- [x] 2.3 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #449`. Archive the change before marking it ready, and, if `tofu/` changed,
  rebase onto `main`'s state commit in the same push, so the owner approves one more `plan-pr` run.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner reads the `plan (main)` plan and approves the `apply` job. Verify with
  `gh label list -R troupe-run/troupe --search cap:config`, and check `board descriptions (main)` succeeded.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #449 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #449 with the pull request and the archived change.
