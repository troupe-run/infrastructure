# Tasks

## 1. Recorded pull requests for each repository's person path

- [x] 1.1 Record website#190 (a person's, its archive commit d0a75a6 has no sign-off; website's rules don't require
  `DCO`) and infrastructure#478 (a person's, every commit signed off; infrastructure's rules require `DCO`) with
  `uv run scripts/auto_merge.py judge <repository> <number> --every --tape <file>`, trimmed as provenance.json says the
  other fixtures were (patch bodies, account URL fields, check-run output, workflow-run fields other than id, name,
  event, head_sha and the actors). Save them as `scripts/tests/fixtures/auto_merge/website-190.json` and
  `infrastructure-478.json`, and add their provenance entries. Verify each tape replays: `judge_every` over it reads
  nothing the tape doesn't hold

## 2. Ask for a sign-off only where main's rules require DCO (design D1-D3)

- [x] 2.1 In `scripts/tests/test_auto_merge.py`, add: website#190 as recorded passes the commits condition and its
  `saw` says website requires no sign-off; infrastructure#478 with one commit's trailer removed fails it with "has no
  Signed-off-by"; infrastructure#478 as recorded passes it, "signed off"; the existing troupe#467 test still fails
  with "has no Signed-off-by"; with troupe#467's rules answer unreadable, the commits condition is an error, never a
  pass; and the rules endpoint is read once per pull request across `required_checks` and `commits`. Verify the
  website case and the unreadable-rules case **fail** on the unchanged code, and the troupe and infrastructure cases
  pass on it. (The read-once case passes there too, trivially: `commits` didn't read the rules. It guards the new
  read.)
- [x] 2.2 In `scripts/tests/test_auto_merge_dependabot.py`, add: website-168 with its commit's trailer removed passes
  Dependabot's commits condition; infrastructure-440 and troupe-579 with the trailer removed fail it with "has no
  Signed-off-by". Verify the website case fails on the unchanged code
- [x] 2.3 In `scripts/auto_merge.py`, give `PullRequest` a cached `required` (the `(context, integration)` pairs from
  `rules/branches/main`, shape-checked as now) and a `sign_off` property (`"DCO"` among the contexts). Make
  `required_checks` use `required`, and `commits` and `dependabot_commits` check the trailer only when `sign_off`,
  saying in `saw` which case applied. Verify 2.1's and 2.2's tests pass, and
  `uv run pytest scripts/tests/test_auto_merge*.py` is green

## 3. Integration

- [x] 3.1 Run `uv run scripts/check.py` and `openspec validate website-automerge-no-signoff --strict`, and verify both
  pass
- [x] 3.2 Run `uv run scripts/auto_merge.py judge website 190 --every` from this branch and verify `commits` is ok,
  saying website requires no sign-off (it still fails `ready`, merged, and `protected`, for its root `package.json`).
  On 2026-12-05: "ok commits: 3 commit(s), each a person's; website requires no sign-off". On main the same read said
  "FAIL commits: d0a75a6 has no Signed-off-by"
- [x] 3.3 Verify the pull request's plan shows no changes: nothing here is delivered or applied. The plan-pr job for
  64f94ed (tofu run 47520013412) said "No changes. Your infrastructure matches the configuration.", with no modes to
  set

## Workflow follow-up

- Open a draft pull request with a Conventional title and `Closes #481`, with the evidence from 2.1, 3.2 and 3.3. Act
  on Claude's review of the last push, then mark it ready.
- Archive the change on the branch before merging. The owner merges by rebase through the merge queue.
- After the merge, comment on #481 with the pull request and the archived change, check it's closed, and check its
  roadmap card says Done.
