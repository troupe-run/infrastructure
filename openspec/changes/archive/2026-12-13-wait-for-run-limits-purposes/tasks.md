# Tasks

## 1. Record the Purposes and the descriptions

- [x] 1.1 Read the `wait-for` and `run-limits` Purposes through `scripts/oob.py`'s `purpose()` from troupe's `main`,
      and add them to `oob/troupe-spec-purposes.json` where design D1 says. Verify the file has 56 entries, its keys
      keep the file's order, the entries match design's quotes, and `git diff` shows only those two added lines
      (troupe `main` 3eee4aaa: 56 entries, sorted, design's quotes, two lines added and `vcs`' line given its
      trailing comma)
- [x] 1.2 Apply the owner's answer on `cap:cues` (design D2) to `tofu/labels/troupe.json`, and record it in design D2.
      Verify the file still holds 36 labels, `git diff tofu/labels/` shows only what the owner chose, any new
      description is at most 100 characters, and `scripts/tests/test_labels.py` passes (owner: option A; 36 labels,
      only `cap:cues` changed, 98 characters, 26 passed)
- [x] 1.3 Check `cap:flows`, `cap:plugins`, `cap:actor-runners`, `cap:config` and `cap:settings` against the Purposes
      (design D2), and leave them unchanged. Verify `git diff tofu/labels/` changes none of them
      (none of the five changed)
- [x] 1.4 Fast-forward onto `origin/main` and run `uv run scripts/oob.py`. Verify it reports nothing about troupe's
      specs or Purposes, and nothing else of this change's but the board's `cues` option if 1.2 changed it. Keep the
      output for the pull request. Stop and revise the change if it reports anything else of this change's (0 behind `origin/main` dd8a3ef3:
      only the board's `cues` option, "oob: 1 difference(s)")

## 2. Verify

- [x] 2.1 Run `openspec validate wait-for-run-limits-purposes --strict` and verify it passes (valid)
- [x] 2.2 Run `uv run scripts/check.py` (with the coordinator's slot) with its output kept in a scratch file, and
      verify every gate passes (all gates passed)

## Workflow follow-up

- Open the draft pull request with `Closes #552`. Archive the change before marking it ready, so a plan (if 1.2 changed
  `tofu/`) is asked for once, for the final head.
- If `tofu/` changed: once the owner approves the plan run, read its plan comment and verify it shows only `cap:cues`'
  description updated in place on troupe-run/troupe's `github_issue_labels`, and nothing else of this change's.
- The owner merges by rebase, through the merge queue.
- If `tofu/` changed: after the merge the owner approves the `apply` job; check `board descriptions (main)` succeeded.
- Check the next `drift (out of band)` run passes (or re-run that job), and tell the coordinator about anything else
  it reports.
- Check #552 is closed and its card on the troupe roadmap board says Done; fix either if not.
- Comment on #552 with the pull request and the archived change.
