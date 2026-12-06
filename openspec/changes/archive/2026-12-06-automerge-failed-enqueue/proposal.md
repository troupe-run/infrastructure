# Proposal

## Why

troupe#675 qualified for auto-merge and was never queued, and the App now refuses to queue it (#491). At 13:19:52Z on
2026-12-05 the App posted its "Queued by auto-merge" record for head 37db2d0, then `enqueuePullRequest` failed with
`Required status check "check" is expected` (run 47524363240). The record goes first by design (auto-merge design D5,
so a head is never queued twice even if what follows fails), and "once per head" reads that record. So the failed
enqueue counts as a queueing: every run since says the App queued 37db2d0 before, and the owner has to queue it by
hand. The comment on the pull request also says it was queued, which isn't true.

The failure itself came from a stale check. The pull request was marked ready about 13:19Z. CI's draft run for the
same head (suite 128507337390, run 47523768203) had reported `check` as skipped, and skipped counts as passed. The
ready run (47524342927, suite 128508866328) started at 13:19:10Z and hadn't reported `check` yet. GitHub judges the
newest run of a workflow, so it still expected `check`. Auto-merge judged the newest `check` run it could see, the
draft run's. Any pull request judged in the minutes after `gh pr ready` can hit this.

## What Changes

- **A failed queueing doesn't count as queued.** The record still goes first. When GitHub refuses the queueing and
  the pull request isn't in the queue, the App rewrites its record to say the queueing failed and why. A failed record
  doesn't stop a later run from queueing that head. The run is red, naming the error.
- **One record per head.** A later attempt on the same head reuses that comment, setting it back to "queued" before it
  queues again, rather than posting another.
- **What stays the same.** A head the App queued, which then left the queue unmerged, is never queued again by the
  App. If the queueing fails and the record can't be corrected, the record stays "queued" and the head is the owner's
  to queue, as now: the safe side is never queueing a head twice. If the queueing reported an error but the pull
  request is in the queue, it counts as queued, with its label.
- **A check from a superseded run doesn't count.** When a newer run of the same workflow, for the same head and
  pull-request event, has started, a required check reported only by an older run doesn't count: the check is still
  expected, and the pull request isn't queued yet. This matches what GitHub enforces when it's queued.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: two added requirements, beside the existing ones, which don't change. "A refused queueing doesn't
  count as queued", with scenarios for the refusal, the next run, a record that can't be corrected, and a refusal
  while the pull request is in the queue. "Only a workflow's newest run reports its checks", with the troupe#675 case.
  They're added rather than appended to "A head is queued at most once" and "Every required check is green on the
  head", so each stays one behaviour under the description limit.

## Impact

- `scripts/auto_merge.py`: `act()` corrects its record when the queueing fails; the required-checks condition leaves
  out check runs from superseded workflow runs, read from the head's pull-request workflow runs, which the
  "pushed by the author" condition already reads (read once for both).
- `scripts/auto_merge_queue.py` (new): the queueing, its record and the comment's text, moved out of
  `auto_merge.py` because the change took that file past the size gate's 48 KiB.
- `scripts/auto_merge_github.py`: the replay can make a mutation or a write fail, and answer a write with a recorded
  body, so tests can drive a refused queueing.
- Tests: `scripts/tests/test_auto_merge.py`, with troupe#675's two runs of CI and their `check` runs as the
  supersession case.
- `docs/development-workflow.md`: the "Once per head" line of auto-merge's "What stops it" says a failed queueing
  doesn't count, and the required-checks line of "What qualifies" says a check counts from its workflow's newest run.
- Nothing is delivered and nothing changes in OpenTofu: `auto_merge.py` runs only in infrastructure, from main's
  checkout. The plan should show no changes.
- troupe#675 itself: its false record stays. Once this merges, the owner can queue it by hand, or delete the App's
  comment so the next run queues it.
