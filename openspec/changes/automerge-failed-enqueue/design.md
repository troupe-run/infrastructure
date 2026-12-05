# Design

## Context

`act()` in `scripts/auto_merge.py` queues a qualifying pull request in three writes: the record comment (marker
`<!-- auto-merge:queued <head> -->`), `enqueuePullRequest` with the judged head, then the `auto-merged` label. The
record goes first (auto-merge design D5) so that a crash or error after it can never lead to a second queueing of the
same head: `not_queued_before()` refuses any head the App's comments mark `queued`. The cost of that order, seen on
troupe#675 (#491), is that a queueing GitHub refuses is still recorded as one, for good.

GitHub refused because `check` was "expected". `required_checks()` takes, for each required context, the check run
with the highest id on the head. On troupe#675 at 13:19:52Z that was the draft run's skipped `check` (suite
128507337390, CI run 47523768203). Marking the pull request ready had started a new CI run (47524342927, suite
128508866328, 13:19:10Z) that hadn't reported `check` yet (it did at 13:47:46Z). GitHub reads a required check from
the newest run of its workflow, so the old skipped result didn't count for it.

## Goals / Non-Goals

**Goals:**
- A queueing GitHub refuses, with the pull request not in the queue, doesn't stop a later run from queueing that head.
- Never queue the same head twice, including when anything after the record fails.
- The record on the pull request says what happened.
- Don't judge a required check green from a run GitHub no longer counts.

**Non-Goals:**
- Clearing troupe#675's existing false record. It's one comment; the owner queues it by hand or deletes the comment.
- Changing what counts as passing (`success`, `skipped`, `neutral`), or anything about checks outside GitHub Actions.
- Retrying within one run. The next event or the 15-minute backstop is the retry.

## Decisions

### D1. Record first, then correct it when the queueing is refused

The order stays: record, enqueue, label. When `enqueuePullRequest` raises:

1. Read the pull request's `mergeQueueEntry` again, fresh (a small GraphQL query, not the cached `data`). If it's in
   the queue, the queueing happened despite the error (a timeout after GitHub acted, say): keep the `queued` record,
   add the label, and report "queued".
2. Otherwise, edit the record (`PATCH repos/<repo>/issues/comments/<id>`) to the `failed` form: marker
   `<!-- auto-merge:failed <head> -->`, a title saying auto-merge tried to queue this head and GitHub refused, the
   error, the same table of what each condition saw, and "the next run tries again". Then raise, so the run is red and
   its line names the error.
3. If the re-read or the edit fails, raise with the queueing's error and say the record still says queued, so
   re-queueing that head is the owner's. The record is left as it is: the safe side.

`not_queued_before()` still reads only `queued` markers, so a `failed` record doesn't block that head.

*Alternatives:*
- **Record after the queueing.** If the queueing succeeds and the comment fails, nothing marks the head; if it then
  leaves the queue, the next run queues it again. That's the double queueing D5 exists to prevent. The hold rule
  also needs the marker to dequeue.
- **Delete the record on failure.** It loses the reason GitHub gave, which is what the owner needs when it keeps
  failing.
- **Require an `AddedToMergeQueueEvent` as well as the marker** (the issue's third option). The event doesn't name the
  head, so tying it to one would mean matching timestamps against pushes. Correcting the record keeps the evidence in
  one place.

### D2. One record per head

Before posting, `act()` looks for the App's comment marking the head `failed`. If there is one, it edits that comment
to the `queued` form instead of posting, and that comment is the record D1 corrects again if needed. So a head that
keeps being refused has one comment, rewritten each time, not one per run. The comment's id comes from the comment
listing (an existing record) or from the POST's answer (a new one). An answer without an integer `id` counts as a
record that can't be corrected (D1 step 3).

Only the App's own comments count, as for every marker (D5).

### D3. A check counts only from its workflow's newest run

`required_checks()` reads the head's workflow runs for the pull-request event, the same listing `pushed_by_author()`
reads (now one cached read for both). For each `workflow_id`, the run with the highest id is the newest; every other
run's `check_suite_id` is superseded. A check run whose `check_suite.id` is superseded is left out before the newest
run of each required context is picked. If that leaves none for a context but there were some, the condition says
`<context> hasn't reported in <workflow name>'s newest run`; the pull request isn't queued yet, and a later run judges
it again.

Check runs from suites that aren't Actions runs for the pull-request event (another App's, or a status) are judged as
before. A run or check run missing `workflow_id`, `check_suite_id` or `check_suite.id` is malformed, and the verdict is
an error, never a pass.

*Caveat:* re-running an older run of a workflow, after a newer one exists, keeps its lower id, so its checks still
count as superseded. That errs towards not queueing, and the owner can queue it.

*Alternative:* stop counting `skipped` as passed. That would refuse every pull request whose CI legitimately skips a
required check (infrastructure's `plan (pull request)` when nothing OpenTofu reads changed), which the spec says
passes.

### D4. Fixtures carry the fields

The recorded fixtures other than troupe#467 were trimmed to workflow-run fields id, name, event, head_sha and the
actors, and check runs without `check_suite`. Each gets `workflow_id` and `check_suite_id` on its workflow runs and
`check_suite: {id}` on its check runs, read from GitHub by run id (`actions/runs/<id>`, `check-runs/<id>`), and the
provenance notes say so. A new fixture, troupe#675 recorded after the fact, holds both CI runs of 37db2d0; the test of
the 13:19:52Z moment removes the ready run's `check`.

The replay learns two things: a tape entry `MUTATION <operation>` holding `{"__error__": ...}` makes that mutation
raise, and `WRITE <method> <path>` holding an answer (or an error) is what that write returns. Without them, writes
answer as now.

## Risks / Trade-offs

- **A refusal that persists turns every run red** (before, the first refusal was red and later runs quietly refused
  the head). That's intended: a pull request the App can't queue needs someone to look. The record names GitHub's
  reason.
- **One more GraphQL read** after a failed queueing, and none otherwise. The workflow-runs listing is already read.
- **A crash between the record and the queueing** still leaves a `queued` record and the head to the owner: D5's
  trade-off, unchanged, and now the only way to get there.
