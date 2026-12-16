# Design

## Context

See proposal.md, Why, for the three gaps and the drops that showed them. What exists (archived change
`2026-12-08-auto-requeue-capacity`, design D1-D8):

- `scripts/auto_merge_requeue.py` runs in `act()` before the safe-PR rule, for every open pull request that isn't in
  the queue. `find_drop` reads the timeline. `judge_group` reads every run of the dropped group and sorts each
  unpassed job with `runner_capacity.classify` into never-started, follower (an aggregate whose annotation names a
  never-started leg as capacity) and other. Any `other`, or a non-Actions check run that didn't pass, ends it.
  `mismatch` compares the group with the pull request's head. The record is one App comment per head with a row per
  group (`<!-- requeue-group <sha> <kind> -->`), and `CAP = 2` counts the rows of kind `requeued`, `refused` and
  `dry-run`.
- The safe-PR rule's `not_queued_before` refuses a head that has a re-queue record, so a drop the path doesn't act on
  never falls through to ordinary queueing. That stays as it is.
- What GitHub shows of the drops, read on 2026-12-16:
  - infrastructure#561's group `faef6fa` (base `20965c9`): every file's added and removed lines equal
    `compare/main...0f462c9`'s. One context line in `mutation-pr.yml` differs: `setup-uv@1db35dd… # v10.4.0` against
    `setup-uv@36300ba… # v10.4.2`.
  - troupe#789's group `e80256d`: `check (macos-latest, Python 3.14)` is cancelled, with runner 0, no steps and the
    "not acquired" annotation. `check` failed, with `legs`' capacity annotation. GitHub's `abandoned` shows only in
    `check`'s own failure message.
  - troupe#771's groups `61e3e8b`, `acf8579` and `3de60e1`, #778's `daefb85` and `b493bf6`, and #786's `796be16`:
    each failed leg ran (it has a runner and 11 steps) and exited 1, and `check` failed after it. Other legs of
    `check` passed. The pull request's own CI run on the same head passed every job.

## Goals / Non-Goals

**Goals:**
- The same path, judged from the same reads, takes the three causes.
- A real failure is never re-queued more than the flaky-leg cap allows, and a failure on the head itself never is.

**Non-Goals:**
- Re-running a group's failed legs to prove a flake. That would need `actions: write` on the App's token, and the
  entry is gone anyway.
- Telling which test flaked, or filing flaky-test issues. A leg is the unit.
- The aggregates' wording for `abandoned` (#581).
- Merge conflicts, which the queue reports as `merge_conflict`, not `failed_checks`.

## Decisions

### D1. One judge, three causes

`judge_group` keeps its reads and adds a cause to what it returns. Each unpassed job of a finished group run ends up
in one of these:

- **never started**, by `runner_capacity.classify`, unchanged;
- a **follower**, by `classify`, unchanged;
- a **flaky leg**, by D2, taken from what `classify` put in `other`;
- **other**, which ends it, as now.

The group is re-queued when nothing is left in `other`, no non-Actions check failed, every run finished, and at
least one job never started or is a flaky leg. The cause is `flaky` when any job is a flaky leg, and `no-runner`
otherwise. A mixed group counts against the smaller cap, which is the safe side.

Alternative considered: a second function beside `requeue()` for flakes. Rejected: it would repeat the drop, match,
record and cap logic, and the owner asked for the existing path to be widened.

### D2. A flaky leg: it passed on the head, and its siblings passed in the group

A job left in `other` is a flaky leg when all of these hold. Only a job that ran (it has a runner) and concluded
`failure` is considered: a leg cancelled after it started, or one that timed out, stays `other`.

1. **It passed on the head.** Read the head's runs (`actions/runs?head_sha=<head>`), keep those with the group run's
   `workflow_id` that aren't `merge_group` runs, and take the newest by run number. It must be completed. In its
   latest attempt's jobs (read with `runner_capacity.read_jobs`), a job of the same name must have concluded
   `success`.
2. **It's a leg whose job didn't fail everywhere.** Its name is `<job> (<matrix values>)`, and at least one other leg
   of `<job>` in the same group run concluded `success`. A failure that the pull request and the new main cause
   together usually fails every leg. A flake usually fails one or two.
3. **A job with no matrix** counts only when it passed on the head (1), and another job in the same run is a flaky leg
   or never started. This is the aggregate, `check` or `guard tests`, failing because of its legs.

If any read fails, or the head has no finished run of that workflow, the job stays in `other`, and the summary says
why. The head's runs are read once per drop, and only when a job is left in `other`. A drop with only never-started
jobs costs no more reads than today.

Alternative considered: count a leg as flaky only after it passes in a later group. That's what happened, but it's
known only after a re-queue, which is the thing being decided. Alternative considered: any failure, re-queued once.
Rejected: a failure on the head itself is the pull request's own, and the sibling rule is cheap.

### D3. Caps per cause, in the same record

`CAPS = {"no-runner": 4, "flaky": 2}` (owner, 2026-12-16), beside `runner_capacity.MAX_ATTEMPTS`. A row's marker gains
the cause: `<!-- requeue-group <sha> <kind> <cause> -->`. A row without one, written before this change, is
`no-runner`, since that was the only cause. A cause's count is its rows of kind `requeued`, `refused` and `dry-run`.
At its cap, the row is `cap`, and the comment says which cause's cap was reached. A group already listed is never
acted on again, whatever its cause. A new push starts a new record, as now.

### D4. `abandoned` is a no-runner drop, and isn't labelled

At the job level, a leg GitHub calls `abandoned` is a never-started leg, so it's already `no-runner`, and the row
names the leg. The word `abandoned` appears only in the aggregate's log: its check run's annotations are "Process
completed with exit code 1" and `legs`' capacity line (read from troupe#789's `check`, job 153056561629). So the App
doesn't say "abandoned". Reading the log for a label isn't worth a read per drop. Planned as a label from the
annotations, and dropped during apply when the recorded group showed none. If #581 makes the aggregate annotate it,
a label can follow then.

### D5. The diff match compares changed lines

`_files` keeps, per file, the status, the previous name, and the patch's added and removed lines (those starting
with `+` or `-`), in order. Context lines and hunk headers are dropped. Without a patch (a binary file, or one too
large), the blob SHA is compared, as now. The commit check (author email, author date, message, in order) and the
force-push check don't change, so an amended or pushed commit still doesn't match.

Alternative considered: compare the trees, the group's tree against the pull request's head merged onto the group's
base. Rejected: the App can't merge without a clone, and the compare API is what it reads already.

### D6. Wording

The comment's heading becomes "**Not this pull request's fault: auto-merge re-queues this**". It explains the causes
in one line each and gives the two caps. Each row's last column names its cause:

- "re-queued (3 of 4); `<legs>` never got a runner"
- "re-queued (1 of 2); flaky: `<legs>` failed here and passed on the head"

The run's line says the same. `not_queued_before` drops "runner-capacity" from its message. `runner_capacity.py`
isn't edited: its comment already says auto-merge re-queues the pull request, up to its limit.

### D7. Where the code and tests go

The flaky-leg check (D2) goes in a new `scripts/auto_merge_flaky.py`, so `auto_merge_requeue.py` stays one review's
read. That file is 17 KiB now, and the size gate warns at 32 KiB. New tests go in a new
`scripts/tests/test_auto_merge_requeue_causes.py`, with recorded tapes under `scripts/tests/fixtures/auto_merge/`
(`infrastructure-561-requeue.json`, `troupe-789-requeue.json`, `troupe-771-requeue.json`, `troupe-786-requeue.json`)
and their provenance. The existing test file is 22 KiB. Its tests keep passing, with the wording and the cap
updated where they name them.

## Risks / Trade-offs

- [A real failure from the pull request and the new main together fails only some legs] → It's re-queued up to 2
  times, about 2 queue runs, then the owner gets it with the command. That bound is the owner's choice of cap.
- [A known flaky test keeps a pull request cycling] → The flaky cap is 2 per head. Each row links the group's runs,
  so a repeated flake can be seen and filed.
- [The head's run tested fewer legs than the group's (a path filter or a different matrix)] → The leg has no
  same-named job on the head, so it stays `other` and isn't re-queued.
- [The compare API's patch omits a file that's too large] → Its blob SHA is compared, as now, which a moved base can
  change. Then it isn't re-queued, the safe side.

## Migration Plan

1. Merge. The evaluator runs main's copy on its next run. Nothing in OpenTofu changes, and no file is delivered.
2. Existing records keep working: their rows count as `no-runner`, so a head with 2 rows has 2 more re-queues for no
   runner, and 2 for a flaky leg.
3. Rollback: revert, or set a repository's `AUTO_MERGE` to `off` (break-glass).
