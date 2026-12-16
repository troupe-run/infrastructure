# Proposal

## Why

The 0.6.0 time sweep (2026-12-16, #584) found merge-queue drops costing more owner time than anything else. The App
already re-queues a drop for runner capacity, within about a minute. But in the week 2026-12-09 to 12-16, three gaps
in that one path left drops that weren't the pull request's fault for the owner to re-queue, hours later:

- **The diff match is stricter than "the same change".** infrastructure#561's second drop (group `faef6fa`) was
  capacity only, but the App logged "its changes differ from the dropped group's". It compares each file's patch with
  its context lines, and main had bumped `setup-uv` on the line next to the pull request's `setup-node` bump. The owner
  re-queued it 10 h later.
- **The cap.** troupe#789 lost four groups to macOS capacity in one outage. The App re-queued the first two, then
  stopped at its cap of 2. The owner re-queued after 7 h and after 2 h. The fourth drop was the one GitHub reported as
  `abandoned` (#581). The App still judged it capacity only, so only the cap stopped it.
- **No path for a flaky leg.** troupe#771 (3 drops), #778 (2) and #786 (1, re-queued 35 h later) each lost a Windows
  or macOS leg that failed and later passed on the same head, unchanged: a `PermissionError` (WinError 5) in
  `test_run_host.py`, a timing assert of 899 s against 900 s. These aren't capacity drops, so the App did nothing.

## What Changes

- **The re-queue path takes three causes, not one: no runner, `abandoned`, and a flaky leg.** It stays the one path
  in `auto_merge_requeue.py`. Every run of the dropped group is still judged from GitHub's API, never from a comment.
- **A flaky leg** is a failed matrix leg that passed under the same name on the pull request's own head, in the
  latest attempt of the same workflow's run. Another leg of the same matrix job must have passed in the group. An
  aggregate that failed counts too, if it passed on the head. Any other failure is still real, and the pull request
  isn't re-queued.
- **`abandoned` is named, not new.** A leg GitHub reports as `abandoned` is a leg that was never given a runner, and
  it's already judged as capacity. The record says GitHub called it `abandoned` when an aggregate's annotation says
  so.
- **The diff match compares only the changed lines.** Per file it compares the status, the rename and each hunk's
  added and removed lines, and ignores context lines and hunk headers. The force-push check and the commit match
  (author, date, message) stay as they are.
- **The cap is counted per cause** (owner, 2026-12-16): up to 4 re-queues for no runner or `abandoned`, which
  GitHub's own annotation proves, and up to 2 for a flaky leg, which is inferred. It's still per
  head, a new push still resets it, and refused and dry-run rows still count.
- **The log and the record say the cause.** The run's line and the App's one comment per head name each re-queue's
  cause. The comment's heading no longer says "runner capacity" only. Rows from older records still parse, as
  capacity.
- **No change for a real failure or a conflict.** A failure that isn't one of the three causes, a `merge_conflict`
  drop, a push since the queueing, `hold`, a draft or a conflict with main all stop it, as now. The safe-PR rule's
  "queued at most once" still refuses a head with a re-queue record.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: the capacity re-queue requirements become drops that aren't the pull request's fault. The trigger
  adds a flaky leg. "The same change" compares changed lines only. The cap is counted per cause. The record and the
  run's line name the cause. "A head is queued at most once" names the wider exception.

## Impact

- `scripts/auto_merge_requeue.py`: the group judge's causes, the flaky-leg check against the head's runs, the diff
  match, per-cause cap and record. If the size gate needs it, the flaky-leg check moves to a new
  `scripts/auto_merge_flaky.py`.
- `scripts/auto_merge.py`: the "queued once per head" message for a head with a re-queue record no longer says
  "runner-capacity".
- Tests: `scripts/tests/test_auto_merge_requeue.py`, with replays of infrastructure#561 group `faef6fa`, troupe#789
  group `e80256d` (`abandoned`), troupe#771 group `61e3e8b` and troupe#786 group `796be16` (flaky), plus a real
  failure, a conflict drop and the cap for each cause.
- Docs: `docs/pull-requests.md`, "Auto-merge".
- No workflow, OpenTofu or delivered file changes. `runner_capacity.py` isn't edited: its classifier is imported as
  it is, and its comment already says auto-merge re-queues the pull request. `auto-merge.yml`'s token already reads
  runs, jobs and annotations.
- #581 stays separate: it covers the aggregates' messages (troupe's `check_result.py`, the delivered
  `guard_tests_needed.py` and `delivery_preview.py`), which the App doesn't read.
