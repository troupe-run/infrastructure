# Design

## Context

See proposal.md, "Why". Three workflows are involved, and two of them are guard files delivered to troupe, website
and claude-plugins:

- `rerun-capacity.yml` (delivered) runs on `workflow_run: workflows: ["*"], types: [completed]`, so every completed
  run of every other workflow creates one of its runs. Its one job, `judge`, has an `if:` that skips its own runs,
  Dependabot's, and runs that passed or skipped.
- `auto-merge.yml` (infrastructure only) runs on `workflow_run` of CI, `guard` and `claude review`, on
  `pull_request_target: [labeled, unlabeled]`, on a 15-minute cron and on `workflow_dispatch`. Workflow-level
  `concurrency: {group: auto-merge, cancel-in-progress: false}` keeps one run in progress and one pending, and a newer
  pending run replaces (cancels) the older one. Its job has no `if:`.
- `dependabot-dispatch.yml` (delivered) runs on `workflow_run` of Dependabot Updates, CI, `guard` and `claude review`,
  and on the same label events. Its `auto-merge` job dispatches `auto-merge.yml` on infrastructure's `main`, for
  every one of those events except Dependabot's, and is skipped in infrastructure.

A run whose jobs are all skipped by their `if:` takes no runner and no job slot, but GitHub still creates it, and it
appears in the run counts. `workflow_run` can filter only by workflow name, branch and activity type, not by
conclusion, so the only way to stop the runner being taken is the job's `if:`.

## Measurements

From the Actions API, every run created 2026-12-04T00:00Z to 2026-12-16T00:00Z in troupe, infrastructure, website
and claude-plugins: 22,557 runs. The list endpoint stops at 1,000 results, so runs were read in 6-hour slices, and in
30-minute slices for the three slices on 2026-12-06 and 12-07 that hit the limit. "Jobs" means runs whose job
started (conclusion `success` or `failure`), which is what takes a runner.

| Workflow | Runs | Per day | Jobs started | What did work |
|---|---:|---:|---:|---|
| rerun-capacity | 11,182 | 932 | 1,442 | about 13 re-runs (latest attempts > 1 re-run by `github-actions[bot]`), plus merge-queue comments |
| auto-merge | 3,305 | 275 | 2,174 | queued about 41 pull requests (`auto-merged` labels added) and its re-queues |
| dependabot-dispatch | 3,505 | 292 | 2,283 | each started one auto-merge or dependabot-issues run |

The runs that started rerun-capacity's judge job (1,462, before its Dependabot and own-run exclusions): auto-merge
`cancelled` 1,052, `guard` cancelled 123, CI failure 62, dependabot-dispatch `startup_failure` 44, CI cancelled 41,
then 140 others. GitHub cancelled every auto-merge run it cancelled before any job started: the three sampled have
`total_count: 0` jobs.

What started auto-merge, by conclusion, across the four repositories (each completion of CI, `guard` or the review
starts it):

| | pull request or push | merge group |
|---|---:|---:|
| success | 2,200 | 330 |
| failure | 85 | 36 |
| cancelled | 222 | 1 |
| skipped | 240 | 183 |

Push runs are 892 of these: CI on `main`, and `guard`, which runs on every branch push, where its required check can
come from. The 975 that D2 drops (cancelled or skipped on a pull request or push, passed or skipped in a merge
group) are 30%.

Label changes on pull requests in the window (issue events): `dependencies` 60, a language label (`python:uv`,
`javascript`, `github_actions`) 60, `auto-merged` 41, `autorelease: *` 9, and `hold` 0.

dependabot-dispatch's `pull_request_target` runs: in troupe, website and claude-plugins all 130 concluded
`startup_failure`. In troupe every one has failed since 2026-12-03T01:25Z, before that day's delivery at 11:28Z, and
every one succeeded before that. In infrastructure, where both jobs are skipped, 36 were skipped and 3 failed at
startup.

Scheduled workflows start late across the org. auto-merge's cron (`7,22,37,52 * * * *`) got 25 runs in 12 days,
1 to 3 a day, at times unrelated to the cron. `schedules.yml` (`0 12 * * *`) started at 05:24, 09:10 and 02:56, and
`mutation.yml` (`23 3 * * *`) as late as 23:28 the day before the next one. Gaps between auto-merge's judging runs:
median 1.2 minutes, 90th percentile 11 minutes, 47 over an hour, longest 10.0 hours.

Runner time, measured as each run's start to its last update: about 227 hours across the three.

The scripts that took these numbers, and their output, are in #590's comment 7770865222. The after-merge measurement uses them over
the first full UTC day after the change is delivered.

## Goals / Non-Goals

**Goals:** none of the three starts a job for an event it will ignore; a skipped event can't cost a judgement it
would otherwise have had; each backstop case has a named cover.

**Non-Goals:** reducing the number of runs GitHub creates for rerun-capacity (D5); fixing why the dispatcher's
label runs fail at startup (filed separately); moving `dependabot-dispatch.yml`'s source out of infrastructure's
`.github/workflows/`, where it creates 91 skipped runs a day and no jobs; changing the re-queue path (#584).

## Decisions

**D1. rerun-capacity skips auto-merge's runs and runs that failed at startup, by the event's fields.** Add
`github.event.workflow_run.path != '.github/workflows/auto-merge.yml'` and
`github.event.workflow_run.conclusion != 'startup_failure'` to the job's `if:`. It's the path, not the name, as the
dispatcher learned (#466): a run's `name` can be its title. A run that failed at startup has no jobs. An auto-merge
run that GitHub replaced in its queue has none either. One that lost its job to capacity needs no re-run, because the
next auto-merge run judges every open pull request again. Alternative: tell a concurrency cancellation from a
capacity cancellation by its timing (seconds against 15 minutes or more). Expressions have no date arithmetic, so the
job would have to start to do that, which is the cost being removed. Excluding auto-merge by path is exact for the
1,052 runs measured.

**D2. auto-merge and the dispatcher start for a completed run only when it can change a verdict.** One condition,
written the same in both files:

```
github.event.workflow_run.conclusion != 'skipped' &&
(github.event.workflow_run.conclusion != 'cancelled' || github.event.workflow_run.event == 'merge_group') &&
(github.event.workflow_run.conclusion != 'success' || github.event.workflow_run.event != 'merge_group')
```

A pull request's run that was cancelled was replaced by a newer push, whose run completes later and starts the
evaluator. A capacity cancellation is re-run by rerun-capacity, and that re-run's completion starts it. A skipped run
(a draft's CI, the review skipping a comment that isn't a reply) changes nothing. In a merge group, success and
skipped mean nothing for the evaluator to do. A failure or cancellation there is how a drop reaches the re-queue
path, so it stays. Failures on a pull request stay too (85 in 12 days), so the change only drops events that
certainly carry nothing. Alternative: only `success` outside the queue. Nothing here shows that a failed review or
`guard` run can never be the event a verdict waits for, and it would save under 3%.

**D3. A label change starts it only for `hold`.** `github.event.label.name == 'hold'` for `pull_request_target`.
`hold` is the only pull-request label `auto_merge.py` reads (`needs:owner` is read on issues, whose label changes
start nothing). In auto-merge.yml the job's `if:` is
`(github.event_name != 'workflow_run' && github.event_name != 'pull_request_target') ||
(github.event_name == 'pull_request_target' && <D3>) || (github.event_name == 'workflow_run' && <D2>)`, so the
schedule and `workflow_dispatch` always pass. In the dispatcher, the auto-merge job's existing condition gains D2
for `workflow_run` and D3 for `pull_request_target`.

**D4. auto-merge's concurrency moves to its job.** At workflow level, a run enters the group before its job's `if:`
is evaluated. So a run whose job will be skipped would still replace the pending run, which is then cancelled without
judging. The skipped run then judges nothing. At job level, only a job that passes its `if:` waits in the group. Same
group name and `cancel-in-progress: false`. The workflow test pins it on the job and its absence at workflow level.
A probe proves the skip doesn't enter the group (tasks, 1.1). If it does enter, the condition moves to a first job that
the judge `needs`, and that job takes a runner only for the events that pass.

**D5. rerun-capacity keeps `workflows: ["*"]`.** The alternative is to list the workflows to watch, which would also
stop GitHub creating runs for auto-merge's and the dispatcher's completions: about 6,800 of 11,182 runs. But a
workflow added later in any target would then go unwatched with no signal, and the list would hold names from four
repositories in one delivered file. A skipped run takes no slot, and slots are the cost #590 names. After D1, D2 and
D3, rerun-capacity's runs fall by the auto-merge runs no longer started (about 1,000 of 11,182) and its jobs by
about 75%.

**D6. The backstop stays, and is recorded as best-effort.** GitHub's scheduler starts every workflow in the org hours
late (Measurements), so no cron here can be made reliable: an hourly cron would be dropped the same way. The cases
the backstop was for, and what now covers each one:

| Case | What starts the evaluator |
|---|---|
| The review resolves its own threads | The review's run, which succeeds after resolving, starts it |
| A person resolves the last conversation | The next event in any of the four repositories (median 1.2 min, longest 10.0 h measured), or a scheduled run, about 2 a day |
| DCO's check completes after CI | The same as a person resolving |
| The merge queue drops a pull request | The merge-queue run's failure or cancellation starts it (D2) |

`pull_request_review_thread` isn't an event that starts a workflow (GitHub's trigger reference), and `check_run`
would start a run for every check in every repository. `docs/pull-requests.md` says that a pull request a person
finishes during a quiet period may wait for the next event, and how to start a run by hand:
`gh workflow run auto-merge.yml -R troupe-run/infrastructure --ref main`.

## Risks / Trade-offs

- [A skipped job still enters the concurrency group] → The probe in 1.1 runs before the workflow is changed. D4
  names the fallback.
- [An event D2 drops did carry information] → Only cancelled and skipped runs outside the queue, and passed or
  skipped runs in it, are dropped. Recorded events from this window are replayed in the tests, and the schedule
  still runs.
- [`hold` arrives through the dispatcher's label path, which fails at startup in the targets] → That's no change from
  today: every one of those runs has failed since 2026-12-03. It's filed as its own bug, and #590's numbers name it.
  In infrastructure the label path works directly.
- [GitHub's string compare is case-insensitive] → `Hold` would match. Labels are declared in tofu, and there's only
  `hold`.

## Migration Plan

1. The owner queues the pull request. After the merge, CI's plan shows the delivery of `rerun-capacity.yml` and `dependabot-dispatch.yml` to troupe, website
   and claude-plugins: one change per file per target, and no other change. The owner approves the apply.
2. `auto-merge.yml` takes effect at merge, since every trigger runs `main`'s copy.
3. After a full UTC day, measure again with the same scripts and post the before-and-after table on #590.

Rollback: revert the commit. The delivery then puts the old files back in each target, through the same plan.
