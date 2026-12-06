# Tasks

## 1. Fixtures and replay (design D4)

- [x] 1.1 Add `workflow_id` and `check_suite_id` to every recorded workflow run, and `check_suite: {id}` to every
  recorded check run, in the fixtures that lack them, read from GitHub by id (`actions/runs/<id>`,
  `check-runs/<id>`); note it in `provenance.json`. Verify every test in `scripts/tests/test_auto_merge*.py` still
  passes on the unchanged code
- [x] 1.2 Record troupe#675 (head 37db2d0, both CI runs, the App's false `queued` record) with
  `uv run scripts/auto_merge.py judge troupe 675 --every --tape <file>`, trimmed as the other fixtures were but keeping
  the fields from 1.1, as `scripts/tests/fixtures/auto_merge/troupe-675.json`, with its provenance entry. Verify it
  replays: `judge_every` over it reads nothing the tape doesn't hold
- [x] 1.3 In `scripts/auto_merge_github.py`, let `Replay` raise for a mutation whose `MUTATION <operation>` entry holds
  an `__error__`, and answer a write from its `WRITE <method> <path>` entry when there is one (an `__error__` raises).
  Verify with tests of the replay itself

## 2. Only a workflow's newest run reports its checks (design D3)

- [x] 2.1 Add tests: troupe#675 with the ready run's `check` removed isn't queued, saying `check` hasn't reported in
  CI's newest run; troupe#675 as recorded passes the required checks; an older run's failed `check` doesn't count
  against the newest run's pass; a workflow run without `check_suite_id` is an error; the workflow runs are read once
  across `required_checks` and `pushed_by_author`. Verify the first case **fails** on the unchanged code
- [x] 2.2 Implement D3 in `scripts/auto_merge.py`. Verify 2.1's tests and the rest of `test_auto_merge*.py` pass

## 3. A refused queueing doesn't count as queued (design D1, D2)

- [x] 3.1 Add tests: a refused enqueue edits the record to the `failed` form with GitHub's error, adds no label, and
  the run is red; a later run with that `failed` record queues the head by editing the same comment back to `queued`,
  posting no new one; a refused enqueue with the pull request found in the queue keeps the record and adds the label;
  a refused enqueue whose record edit fails leaves the record `queued` and the error says re-queueing is the owner's;
  a POST answer without an `id` is treated as a record that can't be corrected; a `failed` marker by anyone but the App
  counts for nothing. Verify the refused-enqueue cases **fail** on the unchanged code
- [x] 3.2 Implement D1 and D2 in `scripts/auto_merge.py`. Verify 3.1's tests and the rest of `test_auto_merge*.py`
  pass. The size gate then refused `auto_merge.py` at 51,899 bytes (limit 49,152), so the queueing, the record and the
  comment's text moved, otherwise unchanged, into `scripts/auto_merge_queue.py`

## 4. Docs and integration

- [x] 4.1 In `docs/development-workflow.md`, make auto-merge's "Once per head" line say a queueing GitHub refused
  doesn't count, and the record says so; and its "What qualifies" line on required checks say they count from the
  workflow's newest run
- [x] 4.2 Run `uv run scripts/check.py` and `openspec validate automerge-failed-enqueue --strict`, and verify both pass.
  On 640ac5e the commit hook's check passed in 214s, and the change validates strictly
- [x] 4.3 Run `uv run scripts/auto_merge.py judge troupe 675 --every` from this branch and verify `required checks` is
  ok, citing CI's newest run. On 2026-12-06: "ok required checks: all 4 green on 37db2d0: [check](…/actions/runs/
  47524342927/job/145695428872)", the ready run's; it still fails "queued once per head" on the false record
- [x] 4.4 Verify the pull request's plan shows no changes: nothing here is delivered or applied. The plan-pr job for
  71c3d47 (tofu run 47589465843) said "No changes. Your infrastructure matches the configuration.", with no modes to
  set. Since then only the rebase onto main and two shorter doc lines changed; the archived head's plan is the final
  evidence

## Workflow follow-up

- Open a draft pull request with a Conventional title and `Closes #491`, with the evidence from 2.1, 3.1, 4.3 and 4.4.
  Act on Claude's review of the last push, then mark it ready.
- Archive the change on the branch before merging. The owner merges by rebase through the merge queue.
- After the merge, comment on #491 with the pull request and the archived change, check it's closed, and check its
  roadmap card says Done. Tell the owner troupe#675's false record stays (queue it by hand, or delete the comment).
