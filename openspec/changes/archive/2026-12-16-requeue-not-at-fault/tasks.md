# Tasks

## 1. Fixtures from the real drops

- [x] 1.1 Record GitHub's responses for four drops as tapes in `scripts/tests/fixtures/auto_merge/`, read the way
  troupe-708-requeue.json was, as the owner's read-only login: `infrastructure-561-requeue.json` (group `faef6fa`, no
  runner, a context line moved by main), `troupe-789-requeue.json` (group `e80256d`, `abandoned`),
  `troupe-771-requeue.json` (group `61e3e8b`, flaky) and `troupe-786-requeue.json` (group `796be16`, flaky). Each
  holds the timeline cut at its drop, the group's runs, jobs, annotations and check runs, both compares, and, for the
  flaky ones, the head's runs and their latest attempt's jobs. Verify that each has an entry in `provenance.json`
  saying how it was read and what was trimmed, and that every key the tests read is in the tape. A read the tape
  doesn't hold fails the test.

## 2. The diff match compares changed lines (design D5)

- [x] 2.1 In `auto_merge_requeue._files`, compare each file's status, previous name, and added and removed lines in
  order, without context lines or hunk headers. Verify with tests: infrastructure#561's group `faef6fa` matches its
  head `0f462c9`; with the old patch comparison (hunk headers dropped, context kept) the same tape doesn't match,
  checked on 2026-12-16. troupe#708's existing match, amended
  commit, pushed commit, truncated compare and moved-hunk tests still pass. A changed added line, a changed removed
  line and a binary file whose SHA differs each don't match.

## 3. Flaky legs and causes (design D1, D2, D4)

- [x] 3.1 In a new `scripts/auto_merge_flaky.py`, judge the jobs `classify` left in `other` for one group run: read
  the head's newest finished non-merge-group run of the same workflow and its latest attempt's jobs, and apply D2's
  three rules. Verify with unit tests that each rule's failure keeps the job in `other`: a leg that failed on the
  head, every leg of the job failed, a job with no legs failing alone, no run on the head, an unfinished head run, a
  head run whose jobs can't be read, a leg missing from the head's run, and a leg cancelled after it started (only a
  leg that ran and concluded `failure` can be flaky). The newest of the head's two CI runs is the one judged.
- [x] 3.2 Make `judge_group` return the cause (`no-runner` or `flaky`) and the flaky legs. Verify with tests over the
  tapes: troupe#771's and #786's groups are `flaky`, naming their legs; troupe#789's (`abandoned`),
  infrastructure#561's and troupe#708's are `no-runner`, naming the leg that never got a runner. A flaky leg beside a real failure, or beside a failed DCO check, isn't
  re-queued.

## 4. Caps per cause, record and wording (design D3, D6)

- [x] 4.1 Replace `CAP` with `CAPS = {"no-runner": 4, "flaky": 2}`. Add the cause to the row marker, and read a row
  without one as `no-runner`. Count each cause apart. Verify with tests: troupe#789's drops 3 and 4 are re-queued
  (3 of 4, 4 of 4); a fifth no-runner drop reaches the cap and gives the command; a third flaky drop reaches the
  flaky cap; a no-runner drop after the flaky cap is re-queued; a mixed group counts as flaky; an old two-row record
  leaves 2 no-runner re-queues; dry-run and refused rows count toward their own cause.
- [x] 4.2 Name the cause in the comment's heading, its rows and the run's line, as D6 says, and drop
  "runner-capacity" from `not_queued_before`'s message. Verify with tests on the exact comment bodies and run lines
  for a no-runner, an `abandoned` and a flaky re-queue. A drop the path doesn't re-queue for a real failure now says
  which jobs failed in the run's line ("dropped for failed checks, not re-queued: …"), where it used to say nothing. The existing tests' expected wording is updated, and none of
  their decisions change.
- [x] 4.3 Through `act()`, troupe#786's flaky drop is re-queued both as the App queued it and with its queueing
  made the owner's (troupe#771's tape holds no compares, so the full flow runs on #786's; provenance.json). A `merge_conflict` drop and a real failure are judged by the safe-PR rule as before. Verify with
  `test_auto_merge_requeue_causes.py`.

## 5. Docs and the bar

- [x] 5.1 Update `docs/pull-requests.md`, "Auto-merge" ("What you see", "What stops it", "A drop for runner capacity
  is re-queued"): a drop that isn't the pull request's fault (no runner, `abandoned`, a flaky leg) is re-queued, with
  the two caps and what a flaky leg is. Then `docs/development-workflow.md`'s line on merge-queue drops, if its wording
  names capacity only. Verify `test_guard_docs.py` and the docs' link checks pass. Done: `development-workflow.md`
  says only that auto-merge re-queues a capacity drop, which stays true, so it's unchanged. `test_guard_docs.py` has
  7 passed.
- [x] 5.2 Mutation check by hand: each of these mutations makes at least one new test fail. Flaky without the
  head-pass rule, without the sibling rule, a lone job with no legs counted, one shared cap, context lines compared,
  a missing cause read as `flaky`. Record which test caught each, here.
  Result (2026-12-16), the first test to fail under each, with the module restored after each:
  - no head-pass rule: `test_a_leg_that_failed_on_the_head_too_is_a_real_failure`
  - no sibling rule: `test_every_leg_of_the_job_failing_is_a_real_failure`
  - a lone job with no legs counted: `test_a_job_with_no_legs_failing_alone_is_a_real_failure`
  - any conclusion taken as flaky (added): `test_a_leg_cancelled_after_it_started_is_a_real_failure`
  - one shared cap: `test_a_no_runner_drop_after_the_flaky_cap_is_requeued`
  - context lines compared: `test_infrastructure_561s_group_matches_though_main_moved_a_context_line`
  - a missing cause read as `flaky`: `test_infrastructure_561s_second_drop_is_requeued_two_of_four`
  - a mixed group counted as no-runner (added): `test_troupe_771s_group_is_a_flaky_drop`
- [x] 5.3 Replay against GitHub: run the new judge read-only on the drops listed in design Context, and record that
  each unfaulted one would be re-queued with its cause. troupe#778's drops are included, and no merge-conflict drop
  is. Record the result here.
  Result (2026-12-16): `judge_group` and `mismatch` were run read-only, through a `Tape` around `gh` as the owner's
  login, on every `failed_checks` drop in the four repositories from 2026-12-09 to 12-16. That's 15 drops on 8 pull
  requests. Every one is not the pull request's fault, and every head matches its group:
  - **no-runner:** troupe#789 ×4; infrastructure#583, #575 and #560; infrastructure#561 ×2, the second of them
    `faef6fa`, which the old match refused.
  - **flaky:** troupe#771 ×3, #778 ×2 and #786.

  Under the caps, all would have been re-queued except troupe#771's third drop, which reaches the flaky cap of 2 and
  goes to the owner. The window had no real failure to replay; the tape tests cover it. The 4 `merge_conflict` drops
  (website#221 and #223, infrastructure#564, troupe#755) aren't `failed_checks`, so `find_drop` never takes them, as
  `test_a_conflict_drop_isnt_requeued` checks.
- [x] 5.4 With the infrastructure slot from the coordinator, run `uv run scripts/check.py` on the finished branch,
  and record the result here.
  Result (2026-12-16, the guard's full check on commit 80eb513f): every gate passed. That's ruff, mypy --strict and
  its win32 run, complexity ("no new or edited function above 25"), size ("no added or grown file above 49,152
  bytes"; `scripts/auto_merge.py` noted at 47,742, as before), 5178 tests passed and 25 skipped, tofu fmt, init and
  validate. tflint isn't installed here, so CI runs it.

## Workflow follow-up

- Archive on the branch, then run the full check again (size gates measure `openspec/specs`), before marking the
  pull request ready.
- No plan is needed: nothing under `tofu/` changes and no delivered file changes. CI posts its own evidence.
- `scripts/**` is protected in infrastructure, so the owner queues the pull request.
- After the merge: comment on #584 with the PR and the archived change, check it's closed and its card is Done, and
  comment on #581 that the App's side of `abandoned` is covered.
