# Tasks

## 1. Record the Purposes and the descriptions

- [x] 1.1 Read the `pauses` and `tools` Purposes through `scripts/oob.py`'s `purpose()` from troupe's `main`, and add
      them to `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has 44 entries, its keys are
      sorted, the entries match #497's quotes, and `git diff` shows only those two added lines (troupe `main`
      40e96d0b: 44 entries, sorted, #497's quotes, two lines added)
- [x] 1.2 Apply the owner's answer on `cap:cues`, `cap:flows` and `cap:performance` (design D2) to
      `tofu/labels/troupe.json`, and record it in design D2. Verify the file still holds 36 labels, `git diff
      tofu/labels/` shows only the descriptions the owner chose to change, each is at most 100 characters, and
      `scripts/tests/test_labels.py` passes (owner: the proposed wording for all three; 36 labels, three descriptions
      changed, 99, 99 and 85 characters, 24 passed)
- [x] 1.3 Check `cap:cli`, `cap:protocol` and `cap:plugins` against the Purposes (design D2), and leave them unchanged.
      Verify `git diff tofu/labels/` changes none of them (none of the three changed)
- [x] 1.4 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's but the board's options for any description changed in
      1.2. Keep the output for the pull request. Stop and revise the change if it reports anything else of this
      change's (0 behind `origin/main` 02aa8de: the board's `cues`, `flows` and
      `performance` options, and the `claude-plugins` projects difference that infrastructure#495 declares,
      "oob: 4 difference(s)")

- [ ] 1.5 Once troupe#677 has merged, read its three new specs' Purposes through `purpose()` from troupe's `main`, add
      them where design D3 says, check the labels each names (asking the owner about any that no longer fit), and
      record the names, quotes and outcome in design D3. Verify the file has 47 entries, its keys are sorted, the
      entries match troupe's `main` and the coordinator's lines, and task 1.4's `oob.py` run is repeated afterwards
      with the same result
- [x] 1.6 Set `cap:config`'s description to design D3's text (the owner's decision: no list of kinds). Verify the file
      still holds 36 labels, `git diff tofu/labels/` adds only that description to 1.2's, it is at most 100
      characters, and `scripts/tests/test_labels.py` passes (36 labels, four descriptions changed in all, 98
      characters, 24 passed)

## 2. Verify

- [ ] 2.1 If `tofu/` changed: once the owner approves the pull request's first `plan-pr` run, read its plan comment and
      verify it shows only the chosen descriptions updated in place on troupe-run/troupe's `github_issue_labels`, and
      nothing else of this change's (name anything `main` has pending separately). Tick this in the same push as the
      archive. If `tofu/` didn't change, tick it saying so
- [ ] 2.2 Run `openspec validate pauses-tools-purpose --strict` and verify it passes
- [ ] 2.3 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes

## Workflow follow-up

- Open the draft pull request with `Closes #497`. Keep it a draft until troupe#677 has merged and task 1.5 is done. Archive the change before marking it ready, and, if `tofu/` changed,
  rebase onto `main`'s state commit in the same push, so the owner approves one more `plan-pr` run.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner reads the `plan (main)` plan and approves the `apply` job. Verify with
  `gh label list -R troupe-run/troupe --search cap:`, and check `board descriptions (main)` succeeded.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #497 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #497 with the pull request and the archived change.
