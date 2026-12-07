# Proposal

## Why

On 2026-12-07/08 the merge queue dropped four pull requests because a macOS job never got a GitHub-hosted runner, not
because anything failed: troupe#711 (twice), troupe#708 and infrastructure#529 (#537). Each time `rerun-capacity`
posted "Dropped from the merge queue for runner capacity, not a test failure … Re-queue with `gh pr merge …`", and
each time the owner re-queued by hand, sometimes hours later. The drop is already told apart from a failure
automatically, yet it costs an owner action and holds up every pull request behind it. Nothing about it needs
judgement: the head the owner (or the safe-PR rule) chose to queue hasn't changed, and nothing failed.

## What Changes

- **The auto-merge evaluator re-queues a capacity-only drop.** On each run, for an open pull request that isn't in the
  queue and whose last queue entry the merge queue removed for failed checks, it reads every workflow run of that
  merge group, judges each with `runner_capacity.py`'s classifier (the one definition of a job that never got a
  runner), and re-queues the pull request when every run that didn't pass lost jobs to capacity only. It acts under
  the troupe-run-merge App's identity, with the token it already has: no permission widens, and no agent queues.
- **Only the exact head that was queued.** Nothing may have been force-pushed since the queueing, and the pull
  request's commits and diff must match the dropped merge group's, so a push after the drop is never queued on someone else's earlier decision. A pull request with `hold`, a draft, a
  conflict, or a group whose runs haven't all finished is left alone.
- **Whoever queued it.** A pull request the owner queued by hand is re-queued as well as one the App queued: the owner
  already chose that head, and a capacity drop changes nothing that was judged.
- **A cap of 2 automatic re-queues per head.** That makes 3 tries in the queue, like the 3 attempts of a re-run. Past
  the cap the App says the owner must re-queue, with the command. A new push is a new head and starts again.
- **No wait.** The re-queue happens on the evaluator's next run, which every CI completion in the four repositories
  starts, with the 15-minute backstop.
- **One comment per head says what was done.** The App's comment on the pull request says it re-queued it (1 of 2,
  2 of 2), or that the cap is reached, or that GitHub refused, and the owner must re-queue. It follows the
  repository's `AUTO_MERGE`: in dry-run it says it would have re-queued.
- **`rerun-capacity`'s comment says auto-merge re-queues it.** Its comment and the aggregates' message for a
  merge-group leg say auto-merge re-queues the pull request automatically, up to the cap, and give the command for
  when it says it can't.
- **What stays the same.** A merge-queue run is still never re-run. A drop with any real failure is never re-queued.
  The safe-PR rule's own "a head is queued at most once" still holds for ordinary queueing; the re-queue is a
  separate, capped path.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: the requirement "A head is queued at most once" now excepts a capacity-only drop. Added requirements
  say when a dropped pull request is re-queued, that only the queued head is, the cap per head, and the comment that
  records it.
- `runner-capacity`: the requirement "A merge-queue entry dropped for runner capacity is reported on its pull request"
  no longer says nothing re-queues it; its comment, and an aggregate's message for a merge-group leg, say auto-merge
  re-queues it up to the cap.

## Impact

- `scripts/auto_merge_requeue.py` (new): finding a dropped entry, judging its group's runs, matching the head, the cap
  and the comment. New rather than in `auto_merge.py`, which is 47 KiB of the size gate's 48 KiB.
- `scripts/auto_merge.py`: `act()` tries the re-queue for a pull request that isn't queued, before judging it; the
  marker pattern gains the re-queue record's kind.
- `scripts/runner_capacity.py` (delivered): the comment's and the merge-group next step's wording. The classifier is
  unchanged and imported by the new module.
- Tests: `scripts/tests/test_auto_merge_requeue.py` (new), with troupe#708's merge group, its three runs and the
  never-started macOS leg as fixtures; `scripts/tests/test_runner_capacity.py` for the wording.
- Docs: `docs/pull-requests.md` ("What stops it", once per head) and `docs/development-workflow.md` ("The merge
  queue isn't re-run").
- **Delivery:** `scripts/runner_capacity.py` goes to every target in `guard_targets`: troupe, website and
  claude-plugins. The plan shows one change to that file in each, and nothing else.
- `.github/workflows/auto-merge.yml` doesn't change: its token already has `actions: read` and `checks: read` (to
  read the group's jobs and annotations), `pull-requests: write` and `merge-queues: write`.
