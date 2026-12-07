# Design

## Context

See proposal.md, Why. What exists:

- `rerun-capacity` (delivered to every governed repository) judges each completed run with `runner_capacity.py`. A
  `merge_group` run is never re-run; when its only failures never got a runner, it comments on the pull request with
  the re-queue command. It runs with the repository's `GITHUB_TOKEN`.
- The auto-merge evaluator (`auto-merge.yml`, infrastructure only, from main's checkout) judges every open pull
  request in troupe, infrastructure, website and claude-plugins under the troupe-run-merge App's token, and queues
  those that pass the safe-PR rule. Every CI, guard and review completion in those repositories starts it (directly
  here, through `dependabot-dispatch.yml` elsewhere), merge-group runs included, and a 15-minute schedule backs it up.
  Its token already has `actions: read`, `checks: read`, `contents: write`, `merge-queues: write` and
  `pull-requests: write`. It never queues a head twice: its `<!-- auto-merge:queued <head> -->` record says which.
- What GitHub shows of a drop, read for troupe#711, troupe#708 and infrastructure#529: the pull request's timeline has
  an `AddedToMergeQueueEvent` (actor: the owner, or `troupe-run-merge`) and then a `RemovedFromMergeQueueEvent` with
  actor `github-merge-queue`, reason `failed_checks`, and `beforeCommit` the merge group's head commit. Every run of
  that group has that commit as its `head_sha` and `gh-readonly-queue/main/pr-<n>-<base sha>` as its branch, where
  `<base sha>` is the commit the group was built on. For #708, `compare/<base>...<group>` gives the pull request's two
  commits rebased, with the same authors, author dates, messages and per-file changes as `compare` of the pull
  request's own merge base and head.

## Goals / Non-Goals

**Goals:**
- No owner action for a drop that was capacity only, in all four repositories, under the App's identity.
- Never re-queue a head nobody chose, or a group with a real failure.

**Non-Goals:**
- Re-running merge-group runs (still pointless: the entry is gone).
- Re-queueing a drop whose group had several pull requests ahead of it failing: only the dropped pull request's own
  group is judged; another pull request's failure is that pull request's.
- Retrying a re-queue GitHub refused.

## Decisions

### D1. The auto-merge evaluator re-queues, not `rerun-capacity`

`rerun-capacity` already knows the drop, but it runs in each repository with `GITHUB_TOKEN`. A queueing made with
`GITHUB_TOKEN` starts no workflow, so the new merge group's CI wouldn't run and the entry would wait forever; and
giving it the merge App's key would put that key in three more repositories' environments. The evaluator already
holds the key, in one environment limited to main, already runs on every merge-group CI completion, and already has
every permission the re-queue needs. No permission widens and no token moves.

Alternative considered: `rerun-capacity` dispatches the evaluator with the pull request's number. Rejected: the
evaluator already runs on that completion, and an input from the event is a thing to validate for nothing.

### D2. Judge the group's runs again; never trust a comment

The evaluator finds drops from the timeline (the last `RemovedFromMergeQueueEvent`, by `github-merge-queue`, reason
`failed_checks`, with no `AddedToMergeQueueEvent` after it) and reads every run whose `head_sha` is its
`beforeCommit`. Each run that didn't pass is classified with `runner_capacity.classify` on its latest attempt, reading
jobs and annotations as `rerun-capacity` does (one definition of a never-started job). The group commit's check runs that
aren't Actions jobs (DCO, another App's) must all have passed too, since the runs don't show them (found in
review). Commit statuses aren't read: every required check is a check run bound to its App
(`tofu/required-checks.json`), so a status can't drop a group, and reading one would need a `statuses` permission
the App doesn't have and this change doesn't add. It re-queues when at least one
job never started, no job failed for another reason, and every run has finished. `rerun-capacity`'s comment is
written by `github-actions[bot]`, which any workflow with `pull-requests: write` can post as; it's never read.

`runner_capacity.py` is imported from the evaluator's checkout of main, through a small adapter from its `Gh` callable
to the evaluator's `GitHub` reader, so the replay in tests covers it.

### D3. The head must be the exact one that was queued

Owner (2026-12-08): only the exact head that was queued, never a later push. Two checks together give that:

- **No push since the queueing.** No `HeadRefForcePushedEvent` on the timeline after the `AddedToMergeQueueEvent`
  (a force-push, a rebase included, gives one even when nothing else changes).
- **The group is the pull request's commits.** The merge group's branch names the base it was built on.
  `compare/<base>...<group head>` and `compare/<merge base>...<pull request head>` must give the same commits (author
  email, author date, message, in order) and the same files with the same status and changes, comparing each file's
  patch with its hunk headers' line numbers dropped (a base that moved shifts them). An ordinary push adds a commit,
  so the commits differ.

Anything else, including a compare that can't be read or is truncated (GitHub returns at most 300 files), is "doesn't
match": not re-queued, and the summary says why. The re-queue then queues the current head by its SHA, so a push in
between makes GitHub refuse it. Alternative considered: compare SHAs with the App's `queued` record. It works only for
heads the App queued; the owner queues most of what drops.

### D4. Whoever queued it

The `AddedToMergeQueueEvent` before the drop may be the owner's or the App's. Both are re-queued (owner, 2026-12-08). Agents can't queue (the guard refuses), so a person's queueing is the owner's.

### D5. Cap and record: one App comment per head

A new marker kind, `<!-- auto-merge:requeue <head> -->`, on one App comment per head, which lists each dropped group
it acted on (its head commit's SHA) and the outcome. Its count of acted-on groups is the head's re-queues. A group
already listed is never acted on again (two runs after one drop); a head with 2 listed is past the cap, and the
comment gains "cap reached". Refused counts, so GitHub's refusal can't loop. The comment is written before the
enqueue, as the `queued` record is (auto-merge design D5), and corrected if the enqueue is refused: a crash between
the two leaves the group counted, never re-queued twice.

The safe-PR rule's "queued once per head" also refuses a head with a re-queue record, so a drop the capacity path
won't act on (already handled, past the cap, or a later real failure) is never queued by the other path instead. A
`dry-run` row counts toward the cap and marks its drop handled: switching a repository to `on` doesn't act on drops it
dry-ran, and the safe-PR rule leaves that head to the owner too (the safe side). `hold` takes a pull request out of the queue only when the record's latest row is `requeued`; one the owner
re-queued by hand past the cap is the owner's.

The cap is 2 per head, and a new push resets it (owner, 2026-12-08), a constant beside
`runner_capacity.MAX_ATTEMPTS`: 3 tries in the queue, like 3 run attempts.

### D6. Where it sits in a run

In `act()`, a pull request that isn't in the queue is first checked for a capacity drop; if it was dropped for capacity
and is under the cap, the re-queue is all that run does for it. Otherwise it's judged by the safe-PR rule as now
(which, for a head the App queued, says re-queueing is the owner's). Reading the timeline costs one GraphQL query per
open, unqueued pull request; runs and compares are read only when a drop is found. The code goes in a new
`scripts/auto_merge_requeue.py`: `auto_merge.py` is at 47 of the size gate's 48 KiB.

The re-queue checks `ready`'s simple facts itself (open, not a draft, base main, no `hold`, no conflict) rather than
the whole safe-PR rule, which an owner-queued pull request needn't pass (D4).

### D7. Wording in `runner_capacity.py`

The comment becomes "Dropped from the merge queue for runner capacity, not a test failure: … Auto-merge re-queues it
automatically, the same head up to its limit, and says so here. If it says it didn't, re-queue with
`gh pr merge …`." The aggregates' merge-group next step says the same in one line. The limit's number isn't repeated
in the delivered file: it lives in one place, `auto_merge_requeue.CAP`, and the App's comment gives it. Nothing else
in the delivered file changes, and `classify` keeps its signature for the import.

### D8. No wait, and the switch

The re-queue happens on the evaluator's next run after the drop, with no delay of its own (owner, 2026-12-08): a
capacity outage already waits inside the new queue run. It follows each repository's `AUTO_MERGE`: `on` re-queues,
`dry-run` records that it would have, `off` does nothing (owner, 2026-12-08).

## Risks / Trade-offs

- [A long outage drops the same head three times] → The cap stops at 2 re-queues, and the comment hands it to the
  owner.
- [GitHub changes the timeline event's fields or reason] → Nothing matches, so nothing is re-queued: the owner
  re-queues as before, from `rerun-capacity`'s comment. A test pins the shape read from troupe#708.
- [A group's other runs are cancelled when the queue drops the entry] → A run cancelled with no annotation counts as
  another failure, so it's not re-queued (the safe side). troupe#708's and infrastructure#529's other runs finished;
  if this shows up, it's a follow-up issue.
- [The diff match is too strict, e.g. a base change touching the same lines] → Not re-queued; the owner re-queues.
  Never the other way.
- [A queue entry that merged a different group of several pull requests] → Each pull request's own drop is judged
  from its own group's runs; a group that failed for another pull request's test isn't capacity-only.

## Migration Plan

1. Merge: the evaluator change takes effect on its next run from main. Nothing in OpenTofu changes for it.
2. The plan delivers `scripts/runner_capacity.py` to troupe, website and claude-plugins: one change to that file in
   each target, which the owner approves. Until it applies there, their comment still says to re-queue by hand, which
   stays true when auto-merge has already done it (the command then finds it queued).
3. Rollback: revert; or set a repository's `AUTO_MERGE` off on GitHub (break-glass), which stops both queueing and
   re-queueing there.
