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

- [x] 1.5 Set `cap:config`'s description to design D3's text (the owner's decision: no list of kinds). Verify the file
      still holds 36 labels, `git diff tofu/labels/` adds only that description to 1.2's, it is at most 100
      characters, and `scripts/tests/test_labels.py` passes (36 labels, four descriptions changed in all, 98
      characters, 24 passed)

## 2. Verify

- [x] 2.1 Run `openspec validate pauses-tools-purpose --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #497`. Archive the change and rebase onto `main`'s state commit in one push,
  so the owner approves a single `plan-pr` run, for the final head (coordinator, 2026-12-06).
- Once the owner approves that run, read its plan comment and verify it shows only the four chosen descriptions updated
  in place on troupe-run/troupe's `github_issue_labels`, and nothing else of this change's (name anything `main` has
  pending separately), before asking for the pull request to be queued. This was a tracked task, moved here because
  the plan runs only after the archive push; the result goes in a comment on the pull request.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner reads the `plan (main)` plan and approves the `apply` job. Verify with
  `gh label list -R troupe-run/troupe --search cap:`, and check `board descriptions (main)` succeeded.
- Check the next `drift (out of band)` run passes (or re-run that job).
- Check #497 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #497 with the pull request and the archived change.
