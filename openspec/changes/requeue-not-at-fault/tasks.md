# Tasks

## 1. Fixtures from the real drops

- [ ] 1.1 Record GitHub's responses for four drops as tapes in `scripts/tests/fixtures/auto_merge/`, read the way
  troupe-708-requeue.json was, as the owner's read-only login: `infrastructure-561-requeue.json` (group `faef6fa`, no
  runner, a context line moved by main), `troupe-789-requeue.json` (group `e80256d`, `abandoned`),
  `troupe-771-requeue.json` (group `61e3e8b`, flaky) and `troupe-786-requeue.json` (group `796be16`, flaky). Each
  holds the timeline cut at its drop, the group's runs, jobs, annotations and check runs, both compares, and, for the
  flaky ones, the head's runs and their latest attempt's jobs. Verify that each has an entry in `provenance.json`
  saying how it was read and what was trimmed, and that every key the tests read is in the tape. A read the tape
  doesn't hold fails the test.

## 2. The diff match compares changed lines (design D5)

- [ ] 2.1 In `auto_merge_requeue._files`, compare each file's status, previous name, and added and removed lines in
  order, without context lines or hunk headers. Verify with tests: infrastructure#561's group `faef6fa` matches its
  head `0f462c9`, and failed before the change, with "its changes differ". troupe#708's existing match, amended
  commit, pushed commit, truncated compare and moved-hunk tests still pass. A changed added line, a changed removed
  line and a binary file whose SHA differs each don't match.

## 3. Flaky legs and causes (design D1, D2, D4)

- [ ] 3.1 In a new `scripts/auto_merge_flaky.py`, judge the jobs `classify` left in `other` for one group run: read
  the head's newest finished non-merge-group run of the same workflow and its latest attempt's jobs, and apply D2's
  three rules. Verify with unit tests that each rule's failure keeps the job in `other`: a leg that failed on the
  head, every leg of the job failed, a job with no legs failing alone, no run on the head, an unfinished head run, a
  head run whose jobs can't be read, a leg missing from the head's run.
- [ ] 3.2 Make `judge_group` return the cause (`no-runner` or `flaky`), the flaky legs, and whether an annotation says
  `abandoned`, reusing the annotations it already reads. Verify with tests over the tapes: troupe#771's and #786's
  groups are `flaky`, naming their legs; troupe#789's is `no-runner` with `abandoned`; infrastructure#561's and
  troupe#708's are `no-runner` without it. A flaky leg beside a real failure, or beside a failed DCO check, isn't
  re-queued.

## 4. Caps per cause, record and wording (design D3, D6)

- [ ] 4.1 Replace `CAP` with `CAPS = {"no-runner": 4, "flaky": 2}`. Add the cause to the row marker, and read a row
  without one as `no-runner`. Count each cause apart. Verify with tests: troupe#789's drops 3 and 4 are re-queued
  (3 of 4, 4 of 4); a fifth no-runner drop reaches the cap and gives the command; a third flaky drop reaches the
  flaky cap; a no-runner drop after the flaky cap is re-queued; a mixed group counts as flaky; an old two-row record
  leaves 2 no-runner re-queues; dry-run and refused rows count toward their own cause.
- [ ] 4.2 Name the cause in the comment's heading, its rows and the run's line, as D6 says, and drop
  "runner-capacity" from `not_queued_before`'s message. Verify with tests on the exact comment bodies and run lines
  for a no-runner, an `abandoned` and a flaky re-queue. The existing tests' expected wording is updated, and none of
  their decisions change.
- [ ] 4.3 Through `act()`, an App-queued troupe#786-shaped flaky drop and an owner-queued troupe#771-shaped one are
  re-queued. A `merge_conflict` drop and a real failure are judged by the safe-PR rule as before. Verify with
  `test_auto_merge_requeue_causes.py`.

## 5. Docs and the bar

- [ ] 5.1 Update `docs/pull-requests.md`, "Auto-merge" ("What you see", "What stops it", "A drop for runner capacity
  is re-queued"): a drop that isn't the pull request's fault (no runner, `abandoned`, a flaky leg) is re-queued, with
  the two caps and what a flaky leg is. Then `docs/development-workflow.md`'s line on merge-queue drops, if its wording
  names capacity only. Verify `test_guard_docs.py` and the docs' link checks pass.
- [ ] 5.2 Mutation check by hand: each of these mutations makes at least one new test fail. Flaky without the
  head-pass rule, without the sibling rule, a lone job with no legs counted, one shared cap, context lines compared,
  a missing cause read as `flaky`. Record which test caught each, here.
- [ ] 5.3 Replay against GitHub: run the new judge read-only on the drops listed in design Context, and record that
  each unfaulted one would be re-queued with its cause. troupe#778's drops are included, and no merge-conflict drop
  is. Record the result here.
- [ ] 5.4 With the infrastructure slot from the coordinator, run `uv run scripts/check.py` on the finished branch,
  and record the result here.

## Workflow follow-up

- Archive on the branch, then run the full check again (size gates measure `openspec/specs`), before marking the
  pull request ready.
- No plan is needed: nothing under `tofu/` changes and no delivered file changes. CI posts its own evidence.
- `scripts/**` is protected in infrastructure, so the owner queues the pull request.
- After the merge: comment on #584 with the PR and the archived change, check it's closed and its card is Done, and
  comment on #581 that the App's side of `abandoned` is covered.
