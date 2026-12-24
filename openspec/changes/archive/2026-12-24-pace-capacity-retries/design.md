# Design

## Context

See proposal.md, "Why". Three pieces already handle a job GitHub couldn't get a runner for, all built on
`runner_capacity.py`'s one rule (GitHub's "was not acquired by Runner" annotation on a cancelled job that had no
runner and ran no steps):

| Piece | Where | Today | The gap |
|---|---|---|---|
| Completion judge | `rerun-capacity.yml` `judge` (delivered), on `workflow_run` | re-runs a capacity-only run at once, up to attempt 3, while it's the newest | 3 attempts last about an hour; it gets a read-only token for Dependabot's runs, so it skips them |
| Aggregates | `guard tests`, troupe's `check`, `claude review completed`, `delivery preview`, via `runner_capacity.py legs` | fail, name the leg as capacity, say what happens next | past attempt 3, the next step is a hand re-run |
| Merge-queue re-queue | `auto_merge_requeue.py`, in infrastructure's auto-merge (every 15 minutes and on `workflow_run`), for every repository | re-queues the dropped head at once, up to 4 times for no runner | 4 re-queues last about an hour |

The evidence comes from troupe run 51329846292, for troupe#908. `created_at` was 12:15:46 and stays the first
attempt's creation time. Attempts 1 to 3 ran from 12:15 to 13:14, two of them re-run by `github-actions[bot]`.
Attempts 4 and 5 were the owner's, at 13:17 and 21:22. Its successor run 51447643065 got a macOS runner on attempt 4
at 00:33. In the 36 hours from 2026-12-23 00:00, troupe had 45 runs that failed or were cancelled, so a sweep over
24 hours reads tens of runs, not thousands.

GitHub limits a run to 50 attempts (changelog 2026-04-10). Past that, the check suite fails with an annotation.

## Goals / Non-Goals

**Goals:**
- No one re-runs or re-queues by hand during a capacity outage of up to 24 hours, in any governed repository.
- A required check passes only for code a runner tested.
- One place decides each step: the completion judge decides the immediate re-runs, the sweep the hourly re-runs, and
  auto-merge the merge queue.

**Non-Goals:**
- Another runner type when one has no capacity (owner, 2026-12-24, Q5: no Intel fallback, and no follow-up issue).
- Pacing the flaky-leg re-queue. A flaky leg isn't capacity, and its cap of 2 stays.
- Re-running a merge-queue run. The queue has already dropped the entry, and auto-merge re-queues it.

## Decisions

### D1: The owner's decisions (2026-12-24, through the orchestrator)
- **Q1 A:** a capacity miss never stands in for a pass, for any length of time. The aggregates keep failing. #655's
  "how long a capacity miss may stand in for a pass" is answered "never".
- **Q2 A:** immediate re-runs up to attempt 3, as now. After that, hourly until 24 hours after attempt 1. After that,
  the hand re-run message with the full command.
- **Q3 A:** the merge queue's own run must get its runner. auto-merge re-queues 4 times at once, then hourly until 24
  hours after that head's first no-runner re-queue. After that, the existing owner re-queue comment.
- **Q4 A:** the sweep re-runs Dependabot's runs on the same pace. The sweep reads only GitHub's API and runs no pull
  request code.
- **Q5 A:** no Intel fallback in this change, and no follow-up issue unless a reason turns up.

Alternatives the owner turned down:
- Q1 B: count a miss as a pass after N hours. That's success for untested code.
- Q2 B: a 12-hour bound. troupe run 51329846292 would have stopped just before capacity came back.
- Q2 C: a larger immediate count. It's used up as fast.
- Q3 B: skip macOS in the queue when the head's run passed it. The queue tests main plus the change, a tree no
  runner tested.
- Q4 B: keep Dependabot's runs as hand re-runs.

### D2: An hourly sweep in the same delivered workflow, in its own script
`rerun-capacity.yml` gains `schedule: cron "41 * * * *"`, off the quarter hour like auto-merge's. It also gains a
`sweep` job, `if: github.event_name == 'schedule'`, and `judge` gets `github.event_name == 'workflow_run' && ...`.
The sweep runs `scripts/runner_capacity_sweep.py sweep --repository "$GITHUB_REPOSITORY"`, which imports
`runner_capacity` (`classify`, `read_jobs`, `read_annotations`, `newest_run_number`), so the definition stays in one
place.

The sweep lives in a new file because `runner_capacity.py` is 19.9 KB. The size gate's warning starts at 32 KB, and
a review reads each file whole. Both files are delivered (`tofu/guard_delivery.tf`), and the job's sparse checkout
names both.

Alternatives:
- A separate workflow file. That's one more delivered file and one more schedule to watch, for the same token and
  checkout.
- Re-running from auto-merge's App, which already runs every 15 minutes. auto-merge only covers repositories with a
  switch, and acts on pull requests. Main's push runs and Dependabot's runs would still be missed, and the App's key
  would be doing work the repository's own token can do.

### D3: What the sweep re-runs
In order, the cheap filters first:
1. **List.** Runs created in the last 24 hours with conclusion `failure` or `cancelled`. That's two listings,
   `created=>=<now-24h>&status=<c>`, up to 3 pages of 100 each. A fourth page is a warning in the summary, and the
   oldest runs aren't judged.
2. **Skip.** Skip what can't hold a never-started job, or isn't this sweep's to re-run: this workflow's own runs,
   `merge_group` runs (auto-merge's), auto-merge runs (by `path`), `startup_failure`, and a run still in progress.
3. **Wait.** Skip a run whose `updated_at` is under 30 minutes ago. That's the completion judge's turn, or the
   previous hourly re-run's.
4. **Still worth testing.** The run must be the newest of its workflow for its branch and event. A `pull_request`
   or `pull_request_target` run also needs an open pull request on its head branch whose head SHA is the run's
   `head_sha`.
5. **Capacity only.** On its latest attempt, `classify(...).capacity_only`.
6. **Re-run.** `POST .../rerun-failed-jobs`, one line in the summary per run judged, and why.

The sweep applies to any attempt number, including attempt 1 or 2. If the completion judge failed, or never ran, the
sweep is the backstop. The judge re-runs within a minute, so the two don't overlap: a run the judge re-ran is in
progress, or was updated under 30 minutes ago.

Alternative: only re-run attempt 3 and later, plus Dependabot's. That's a second rule to keep in step, and a judge
that fails to read GitHub would leave a run stuck.

### D4: The pace and the bound
- **The bound** is 24 hours from the run's `created_at`, which is attempt 1's creation time, kept across re-runs.
  It's an hourly re-run, so at most 3 + 24 = 27 attempts, under GitHub's 50.
- **The rest** is 30 minutes, measured from the attempt's `updated_at`. GitHub starts a schedule late, and a sweep
  that waited 60 minutes would often skip an hour. With 30, each failed attempt is re-run at the next sweep that
  comes 30 minutes or more after it, so about hourly.
- **Past 24 hours,** the sweep's summary line and the aggregate's next step both give
  `gh run rerun <id> -R <repo> --failed`.

The constants live in `runner_capacity.py` (`IMMEDIATE_ATTEMPTS = 3`, `HOURLY_FOR = 24h`, `REST = 30min`), since
`legs` reads them to word the next step.

### D5: What an aggregate says next
`legs` reads the run, one more API call, for its `created_at`. It then says one of these:
- attempt below 3: "re-run automatically as attempt <k+1> of 3 if nothing else failed", as now;
- within 24 hours of `created_at`: "re-run hourly while it's the newest run, until <created_at + 24h, UTC>, then
  by hand with `gh run rerun <id> -R <repo> --failed`". The judge says a superseded run is superseded first, since
  nothing re-runs it (review of #656);
- past it: "re-run by hand with `gh run rerun <id> -R <repo> --failed`";
- in a merge group: as before, "auto-merge re-queues #n", plus the command. troupe's tests pin that wording, and
  auto-merge's own comment on the pull request gives the pace. The delivery preview of #656's first ready push
  failed on that pin with a version that named the pace here.

If reading the run fails, it falls back to the hand re-run wording, with a warning. That's the safe side: it
overstates what's needed and never claims a re-run that won't happen. It still exits 0, so nothing in `legs` can turn
a red check green.

### D6: auto-merge's paced re-queue reads the time from its own record
The record is the App's one comment per head. It's created at the head's first re-queue, and updated only when a
row is written. So:
- the comment's `created_at` is the first re-queue;
- its `updated_at` is the previous row: a re-queue, a refusal or a dry-run, which all count.

In `requeue()`, for cause `no-runner` with `done >= 4`:
- 24 hours or more since `created_at`: write the `cap` row, as now. The owner re-queues.
- under 60 minutes since `updated_at`: return a handled `Outcome` with "waiting: re-queued after <time>". No row is
  written, so `record.has(group)` stays false and the next run judges the drop again.
- otherwise: re-queue, with the row "re-queued (hourly, until <created_at + 24h>)".

Each run judges the group afresh, so a new push, `hold` or a real failure in a later group stops it, as for any drop.
auto-merge runs every 15 minutes, so a re-queue falls due within 15 minutes of its hour.

Alternative: a timestamp in each row's marker. That's more robust if someone edits the comment. But old rows have no
timestamp, and the marker format would change for every reader. An edit by the owner moves `updated_at` later, which
only delays a re-queue: the safe side.

### D7: Security
- The sweep runs on `schedule`, so from the default branch's copy. It checks out only the two scripts, with
  `persist-credentials: false`.
- It reads run ids, branches, SHAs and timestamps from the API as data. Nothing from the API is interpolated into a
  shell command, and branch names are URL-quoted in queries.
- Its token has `actions: write`, `checks: read`, `contents: read` and `pull-requests: read`. That's the judge's
  permissions, with pull requests as read: it comments on nothing.
- A re-run runs the run's own workflow at its own commit, with that run's original restrictions. A fork's or
  Dependabot's run keeps its read-only token and gets no secrets, as with a hand re-run. So an external pull request
  gains nothing it couldn't get from the owner's hand re-run. The environment approval on pull request tofu plans is
  untouched: a re-run of a job that waits on an environment waits again.

## Risks / Trade-offs

- **The extra attempts take macOS queue time.** Each costs a 15-minute queue slot during an outage, about 24 a day
  per stuck run. → The bound is 24 hours. Re-runs stop once the pull request moves on (D3 step 4), and runners on
  public repositories cost nothing.
- **The API budget.** The sweep makes about 4 calls per run it judges, and about 50 failed runs a day, under the
  token's 1,000 calls an hour per repository. → At most 3 pages per conclusion, and a warning past that.
- **GitHub may cancel a re-run differently.** If GitHub rewords its annotation, nothing counts as never-started, and
  nothing is re-run: the same safe failure as today.
- **Dependabot re-runs by `github-actions[bot]`.** auto-merge already treats that actor as not a push (`rerunners`),
  so a Dependabot pull request stays auto-mergeable. The test pins the actor list. A live check is part of the
  delivery task: the sweep's summary on the first Dependabot capacity miss after delivery.
- **The schedule turns off after 60 days without activity.** `scripts/watched-schedules.json` gets
  `rerun-capacity.yml` for infrastructure, troupe, website and claude-plugins, so a stopped schedule is reported.
  Until the delivery is applied, a target has no schedule, and the watch may report it as never having run. The
  watch's issue closes itself after a clean run.

## Migration Plan

1. This pull request merges in infrastructure. The plan delivers `rerun-capacity.yml`, `runner_capacity.py` and the
   new `runner_capacity_sweep.py` to each target in `guard_targets`: troupe, website and claude-plugins. That's one
   change per file per target in the plan, approved by the owner, from a commit whose CI is green on all three OSes,
   with each target's delivery preview passed.
2. The re-queue pacing takes effect in infrastructure's auto-merge as soon as the pull request merges. It acts for
   every repository auto-merge covers.
3. Rollback: revert the commit and deliver again. The judge is unchanged, so a revert leaves today's behaviour.
