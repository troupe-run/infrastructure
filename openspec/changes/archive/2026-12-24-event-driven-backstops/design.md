# Design

## Context

See proposal.md, "Why". Every scheduled workflow in the org, measured on 2026-12-24 (#664's table, plus runs read
at 11:07 UTC):

| Workflow | Cron (UTC) | Watched | What the schedule is for | Hours late | Doesn't run |
|---|---|---|---|---|---|
| infrastructure `auto-merge.yml` | `7,22,37,52 * * * *` | 1 day | The net for what starts no workflow: the last conversation resolved, DCO finishing after CI. It's also the clock for the paced no-runner re-queue, hourly after 4 | A ready pull request waits for the next CI, guard, review or hold event in any of the four repositories. Real gaps of 4 to 7 hours (05:49, 12:44, 19:21, 23:47, 03:44, 10:58) | Same wait, with no bound in a quiet org. Never unsafe: it only queues what passes the rule |
| `rerun-capacity.yml`, in all 4 repositories (sweep job) | `41 * * * *` | 1 day | The only clock for re-running a capacity-only failure after the judge's 3 attempts, and for Dependabot's runs, which the judge skips | About 5 sweeps in the 24-hour window instead of about 23 | No scheduled run in any repository in the 4.5 hours since delivery. A run stays red until it's re-run by hand |
| infrastructure `tofu.yml` | `0 6 * * *` | **no** | The daily drift plan of main. Its apply waits for the owner's approval | Drift is seen hours later, which does no harm. Runs started between 11:32 and 16:44, with one gap of about 40 hours | Drift detection stops, and with no watch nothing notices |
| infrastructure `schedules.yml` | `0 12 * * *` | it's the watch | Notices schedules that stopped | Fine | Nothing notices stopped schedules |
| infrastructure `dependabot-issues.yml` | `37 4 * * *` | 2 days | Already event-driven. Only the daily run closes the tracking issue | Fine | The tracking issue stays open longer |
| infrastructure `mutation.yml` | `23 3 * * *` | 2 days | The nightly incremental run | Runs at about 10:30. Nothing depends on the time of day | Watched |
| website `vocabulary-daily.yml`, `links-weekly.yml`; `dependency-report.yml` in 3 repositories; infrastructure `openspec-pin.yml` | daily or weekly | 2 or 8 days | Reports | Fine | Watched |

No other repository in the org has a scheduled workflow. The probe, spike and bakeoff repositories have none that
anything depends on.

So the daily and weekly crons are fine, apart from documenting the lateness and watching `tofu.yml`. The sub-daily
ones are the class to fix: the sweep, and auto-merge's net.

Facts that shape the approach:

- The judge job (`rerun-capacity.yml`) already starts on every completed run except these: one that passed or was
  skipped, a `startup_failure`, this workflow's own runs, auto-merge's runs, and runs Dependabot started or re-ran.
  That's every completion that can leave something for the sweep, apart from Dependabot's.
- The sweep (`runner_capacity_sweep.py`) is idempotent within REST. It re-runs a run only when the run's latest
  attempt finished 30 minutes ago or more. A re-run starts a new attempt, so the next sweep skips that run.
- auto-merge's `if:` passes every event that isn't `workflow_run`. The dispatcher in troupe and claude-plugins
  relays `workflow_run` alone.
- `check_suite` runs the default branch's copy of a workflow. GitHub doesn't fire it for suites made by GitHub
  Actions, which is fine here: DCO is its own App. The Actions event policy that blocked `pull_request_target`
  (#595) might block `check_suite` too. The probe finds out.

## Goals / Non-Goals

**Goals:**
- Each sub-daily design runs on the events it backs up. The cron only covers a quiet repository.
- The watch notices when the net itself has stopped or thinned to almost nothing.
- No new credential, host, job that holds a runner, or event path that runs a pull request's code.

**Non-Goals:**
- An external clock or a long-running dispatcher (options B and C, which COORDINATOR turned down on 2026-12-24,
  since each needs the owner). They are revisited only if the watch keeps finding thinned nets after this change.
- A trigger for a resolved conversation. No Actions event reports one. It's left as a follow-up (D7, #667).
- Changing any daily or weekly workflow's behaviour.

## Decisions

### D1: The decisions (COORDINATOR, 2026-12-24)
- **Option A.** Events are the main clock, and cron is the net. B and C were turned down: B is a heartbeat job that
  holds a runner, and C is an external clock with its own credential.
- **`min_runs_per_day: 2`** for `auto-merge.yml` and each `rerun-capacity.yml`, per entry in
  `scripts/watched-schedules.json`, so it can be tuned. The watch checks that the net is alive, not that GitHub
  keeps the schedule.
- **`check_suite` depends on the probe.** If the probe shows GitHub doesn't deliver it for DCO, it's dropped, the
  result is recorded here, and a follow-up on the board names the gap.
- **Remaining gaps are named** (D7) and filed as follow-ups.

### D2: The sweep is a second step of the judge job
`judge` gains a step after "Judge the run", with `if: ${{ !cancelled() }}`, that runs
`runner_capacity_sweep.py sweep --repository "$GITHUB_REPOSITORY"`. The sparse checkout gains the sweep script. The
scheduled `sweep` job stays as it is.

The job already holds every permission the sweep needs: `actions: write`, `checks: read` and `contents: read`. It
holds `pull-requests: write` as well, which the sweep doesn't use. It reads pull requests, and comments on nothing.
The step reads nothing from the event. Its only input is `$GITHUB_REPOSITORY`.

Alternatives:
- A `sweep` job on `workflow_run` beside the judge. That's a second runner for each completion, asked for during
  the very outage it's meant to ride out.
- A sweep on every completion, passing runs included. That's many more sweeps in a busy repository, and a passing run
  leaves nothing new to re-run. A capacity outage shows up as failures and cancellations, which the judge already
  takes.
- A throttle, so that only one event-started sweep runs every N minutes. That needs state across runs. REST already
  keeps a sweep from re-running a run twice, so a throttle would only save API calls. Those calls are bounded by the
  number of runs that don't pass: troupe had 45 in 36 hours on 2026-12-23.

### D3: "Already running" is not a failed re-run
Two judge jobs can finish seconds apart, and their sweeps can both find the same run due. The second
`rerun-failed-jobs` call is refused while the first one's attempt is queued. The sweep treats GitHub's "already
running" refusal as a summary line and not a failure. Any other refusal still exits 1 (spec: runner-capacity). The
refusal, read from a real call on 2026-12-24 (task 1.1), is `403 Forbidden`, `"This workflow is already running"`,
which gh reports as `This workflow is already running (HTTP 403)`.

### D4: auto-merge on DCO's check suite
**The probe (2026-12-24, task 1.2) confirmed it.** On `troupe-run/infra-probe-check-suite`, once the owner had added
the repository to the DCO App's selection, an unsigned commit to
[infra-probe-check-suite#1](https://github.com/troupe-run/infra-probe-check-suite/pull/1) got DCO's suite
(`action_required`). A workflow on `check_suite: types: [completed]` then ran (run 51577900935), and it logged
`slug=dco`. No event policy refused the event. A plain push got no DCO suite, since DCO checks pull requests.

- **infrastructure:** `auto-merge.yml` gains `check_suite: types: [completed]`. The judge's `if:` gains a clause for
  that event: `github.event.check_suite.app.slug == 'dco'`. Other events keep their current clauses. The slug is
  confirmed by the probe, and it's held in `scripts/tests/automation_events.py` with the other conditions.
- **troupe and claude-plugins:** `dependabot-dispatch.yml` gains the same trigger, and its auto-merge job gains the
  same clause. It starts auto-merge with the token and environment it already uses. It reads nothing else from the
  event.
- **website:** website requires no DCO, so the DCO App makes no suite there and the clause never matches. The
  delivered file is the same everywhere.

Security: `check_suite` runs the default branch's file. Both jobs check out only main's files or nothing. The event
is read only in the `if:`. A fork's pull request gets nothing more than it gets from CI completing today.

Alternative: `check_run` for DCO's check. It fires once per check rather than once per suite. That's the same
information with more events.

### D5: The watch counts scheduled runs in the last 24 hours
An entry may set `min_runs_per_day`, a positive whole number. For such an entry, the watch makes one more read:
`runs?event=schedule&created=>=<now-24h>&per_page=1`, taking `total_count`. It reports a problem when that count is
below the minimum. Only `schedule` runs count. For rerun-capacity, the judge's runs on completions would otherwise
hide a cron that has stopped. The problem names the count and the minimum, and says that the workflow's events still
run it. Its fix is to check GitHub's status, and to turn the schedule off and on again if it has stopped.

`max_age_days` stays 1 on these entries. It catches a stop sooner than the rate check, which waits for a full day.

### D6: Crons off the hour, tofu.yml watched
`tofu.yml` moves from `0 6 * * *` to `17 6 * * *`, and `schedules.yml` from `0 12 * * *` to `11 12 * * *`. `tofu.yml`
joins the watch with `max_age_days: 2` and no minimum. Its schedule is daily, and its apply still waits for the
owner's approval. A test pins each workflow's cron minute as non-zero.

### D7: What stays on the cron (follow-up issues)
1. **A resolved conversation.** Resolving a review thread starts no workflow, and no Actions event reports it. The
   pull request waits for the next event in any of the four repositories, or for the cron. Follow-up: whether the
   review's own completion, or another source of events, can cover it (#667).
2. **A Dependabot capacity failure in a quiet repository.** The judge skips Dependabot's runs, since its token is
   read-only for them, so no event-started sweep runs for them. They wait for the cron, or for another run in the
   same repository that doesn't pass. Follow-up: whether a Dependabot run's completion may start the sweep alone,
   whose writes need a token the judge doesn't get (#668).
3. **If the probe drops `check_suite`**, a third: DCO finishing after CI waits for the next event or the cron.

## Risks / Trade-offs

- [A sweep's API calls on each completion that doesn't pass] → bounded by REST and by the number of such runs. The
  job's summary shows each sweep's lines. If the rate limit ever bites, a throttle is the next step (D2).
- [The judge job takes longer] → the sweep lists runs and reads each due run. It's under `timeout-minutes: 5`, and
  task 2.2 raises that to 10 to match the scheduled sweep.
- [A judge job that fails because of the sweep] → the job's conclusion is red. That's this workflow's own run, which
  the judge skips, so nothing loops.
- [`check_suite` fires for every App's suite] → the `if:` admits DCO's alone, so other Apps' suites start a run that
  skips its job and takes no runner.
- [A rate minimum that GitHub itself fails] → the issue says why, and 2 a day is below what GitHub has given every
  sub-daily cron here so far. A dead cron (0 runs) is what it's meant to find.

## Migration Plan

1. Merge. `auto-merge.yml`, `schedules.yml`, `tofu.yml` and the watch take effect on infrastructure's main.
2. The plan's delivery writes `rerun-capacity.yml`, `runner_capacity_sweep.py` and `dependabot-dispatch.yml` to
   troupe, website and claude-plugins (`guard_targets`). It shows one change per file per target, and the owner
   approves it.
3. Rollback: revert the commit. The next delivery restores the previous files. Nothing is stored that needs undoing.
