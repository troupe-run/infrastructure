# Tasks

## 1. Probes (design D3, D4)

- [x] 1.1 Find GitHub's refusal of a re-run of a run that's already running. In `troupe-run/infra-probe-check-suite`
  (created with `gh repo create troupe-run/infra-probe-check-suite --public --add-readme`), add a workflow with a job
  that fails. Once it has failed, call `rerun-failed-jobs` on it twice, a second apart. Record the second call's status
  and message as a fixture for task 2.1.
  Verify: the fixture file holds the real response, and the fixture README names the run and the date.

  Done (owner's go in this tab, 2026-12-24): the first `rerun-failed-jobs` on probe run 51574177469 was answered
  `201 Created`, the second, a second later, `403 Forbidden` with `"This workflow is already running"`. gh's stderr
  is `scripts/tests/fixtures/runner-capacity/rerun-already-running.stderr`, and the fixture README says so.
- [x] 1.2 Probe `check_suite` for DCO in the same repository:
  - add a workflow on `check_suite: types: [completed]` that only echoes `github.event.check_suite.app.slug`, through
    env;
  - open a pull request with a commit that has no sign-off;
  - see whether DCO's suite starts a run, with what slug, and whether GitHub refuses the event (a
    `startup_failure`, or no run at all).

  If DCO doesn't run on the probe, record that, and ask COORDINATOR whether DCO may be installed on it.
  Verify: the run's id and log, or the evidence that no run started, recorded under D4 in design.md. If the event
  doesn't reach a workflow, mark group 3 dropped (D1), and file the follow-up from D7.3 with
  `gh issue create -R troupe-run/infrastructure --project "troupe roadmap"`.

  Done: DCO wasn't on the probe at first. The owner added it to the DCO App's selection (owner decision,
  2026-12-24, option A). A second unsigned commit (565e4cd0) on
  [infra-probe-check-suite#1](https://github.com/troupe-run/infra-probe-check-suite/pull/1) got DCO's suite
  (`action_required`), and the `check_suite` workflow ran (run 51577900935), logging `slug=dco`. Nothing refused
  the event. Group 3 goes ahead; recorded in design D4.

## 2. The sweep rides on the judge (design D2, D3)

- [x] 2.1 In `scripts/runner_capacity_sweep.py`, treat the "already running" refusal from task 1.1 as a summary
  line, not a failed re-run. Update the docstring to say the sweep runs after the judge and hourly.
  Verify: new tests in `scripts/tests/test_runner_capacity_sweep.py` pass:
  - the fixture's refusal gives an "already re-running" line and exit 0;
  - any other refusal still exits 1, after the rest are judged.

  Done: `uv run pytest scripts/tests/test_runner_capacity_sweep.py` passed 34 tests on 2026-12-24, three of them
  new: the fixture's refusal, another 403, and the constant read against the fixture.
- [x] 2.2 In `.github/workflows/rerun-capacity.yml`, add the sweep step to `judge`, after "Judge the run", with
  `if: ${{ !cancelled() }}`. Add `scripts/runner_capacity_sweep.py` to its sparse checkout. Raise its
  `timeout-minutes` to 10. Update the header comment.
  Verify: `scripts/tests/test_rerun_capacity_workflow.py` pins all of these, and passes:
  - the judge's steps, in order, and the sweep step's `if`;
  - that the sweep step passes only `$GITHUB_REPOSITORY`, through env, with no `${{ }}` in its `run`;
  - the checkout paths;
  - that the triggers, the scheduled `sweep` job and the judge's permissions are unchanged.

  A test mutating each pin fails.

  Done: `uv run pytest scripts/tests/test_rerun_capacity_workflow.py` passed 67 tests on 2026-12-24, with a
  mutation for each new pin (the step's `if`, its command and env, the order, the checkout, the timeout).
- [x] 2.3 Document the two clocks: `docs/development-workflow.md`'s runner-capacity section, and the scheduled
  workflows' lateness (6 to 8 hours; none may assume a time of day).
  Verify: `uv run scripts/check.py` passes its docs checks, and the section names both clocks and the hourly net.

  Done: `docs/development-workflow.md` gains "The sweep's clocks" under runner capacity and a "Scheduled
  workflows" section; README's schedule watch paragraph names `min_runs_per_day` and links it. The new text moved to
  `docs/scheduled-workflows.md` when development-workflow.md hit its size ceiling; the docs gates passed in
  87084ce4's full check.

## 3. auto-merge on DCO's check suite (design D4; dropped if task 1.2 says so)

- [x] 3.1 Add `check_suite: types: [completed]` to `.github/workflows/auto-merge.yml`, and the slug clause to the
  judge's `if:`. Add it to `scripts/tests/automation_events.py`'s condition, which both files share.
  Verify: tests in `scripts/tests/test_auto_merge_workflow.py` pass:
  - DCO's suite starts the judge;
  - another App's suite doesn't;
  - every existing `workflow_run` case is unchanged.

  Done: `uv run pytest scripts/tests/test_auto_merge_workflow.py` passed 57 tests on 2026-12-24, against the real
  suites in `fixtures/automation-events/suites.json`, with a test that the job checks out main alone for a fork's
  suite.
- [x] 3.2 Add the same trigger and clause to `.github/workflows/dependabot-dispatch.yml`'s auto-merge job.
  Verify: tests in `scripts/tests/test_dependabot_dispatch_workflow.py` pass:
  - DCO's suite starts auto-merge;
  - another App's suite starts no job;
  - the dependabot-issues job doesn't start for a check suite;
  - nothing else in the event is read.

  Done: `uv run pytest scripts/tests/test_dependabot_dispatch_workflow.py` passed on 2026-12-24 (221 with the
  other two workflow files), troupe and claude-plugins each.
- [x] 3.3 Update `docs/pull-requests.md`, "Auto-merge": DCO is an event now, and the cron is the net for a resolved
  conversation.
  Verify: the docs checks pass.

  Done: `docs/pull-requests.md` and `docs/scheduled-workflows.md`; the docs gates passed in this commit's full
  check.

## 4. The watch (design D5, D6)

- [x] 4.1 In `scripts/watch_schedules.py`, read the optional `min_runs_per_day`, and report a problem when the
  scheduled runs created in the last 24 hours are below it.
  Verify: tests in `scripts/tests/test_watch_schedules.py` pass, for each scenario of "A thinned net is a problem":
  - 1 run under a minimum of 2;
  - 3 runs over it;
  - 0 scheduled runs while event runs are plenty;
  - no minimum set;
  - a malformed minimum (0, `"2"`, 2.5) fails before reading GitHub;
  - a failed count read is a ReadError.

  Done: `uv run pytest scripts/tests/test_watch_schedules.py` passed 90 tests on 2026-12-24. The count's
  fixture, `runs-count.json`, is auto-merge's real answer read that day (fixture README).
- [x] 4.2 In `scripts/watched-schedules.json`, set `min_runs_per_day: 2` on `auto-merge.yml` and on each
  `rerun-capacity.yml`, and add infrastructure's `tofu.yml` with `max_age_days: 2`.
  Verify: the declaration test pins the entries. A local run,
  `uv run --no-config --no-project --python 3.15 scripts/watch_schedules.py`, prints each entry's result, including
  the counts, and changes nothing.

  Done: the declaration tests pass (same run). The local run on 2026-12-24 printed
  `infrastructure/auto-merge.yml: running on its schedule, 5 scheduled run(s) in the last 24 hours`, and "never
  run on its schedule" for `rerun-capacity.yml` in all four repositories, about 5 hours after its delivery. It
  wrote nothing.
- [x] 4.3 Move `tofu.yml`'s cron to `17 6 * * *` and `schedules.yml`'s to `11 12 * * *`. Update `tofu.yml`'s
  comment, and README's "Running a plan" if it names 06:00.
  Verify: `scripts/tests/test_schedules_workflow.py` pins a non-zero minute. A new test pins a non-zero minute for
  every workflow in `.github/workflows/` that has a schedule, and fails on a mutated `0 6 * * *`.

  Done: `uv run pytest scripts/tests/test_cron_minutes.py scripts/tests/test_schedules_workflow.py` passed
  42 tests on 2026-12-24. The new test is `scripts/tests/test_cron_minutes.py`. README's two times are updated.

## 5. Follow-ups and evidence

- [x] 5.1 File the follow-ups from design D7.1 and D7.2, each on the board, each saying it arose from #664.
  Verify: `gh issue view <n> -R troupe-run/infrastructure --json projectItems` shows each on the troupe roadmap.

  Done: #667 (D7.1, a resolved conversation) and #668 (D7.2, a Dependabot capacity failure in a quiet
  repository), each in Todo on the troupe roadmap, checked on 2026-12-24.
- [x] 5.2 Run `openspec validate event-driven-backstops --strict` and the full `uv run scripts/check.py` (with the
  slot).
  Verify: both pass. The size gates' lines are read and recorded here.

  Done: `openspec validate event-driven-backstops --strict` is valid, and c623d077's full check passed in 494s on
  2026-12-24 (5,882+ tests). Size lines: README.md 48,110 bytes and docs/development-workflow.md 74,732 bytes, each
  noted above the 32,768 warning; no added or grown file is above 49,152, and development-workflow.md is under its
  74,752 ceiling.
- [x] 5.3 The plan: the PR body names the expected plan, which is a delivery of `rerun-capacity.yml`,
  `runner_capacity_sweep.py` and (unless group 3 was dropped) `dependabot-dispatch.yml` to troupe, website and
  claude-plugins, one change per file per target, and nothing else.
  Verify: the PR body lists them, or the owner's local plan shows them.

  Done: the PR body's "Expected plan" lists the three files for troupe, website and claude-plugins, 9 changes.

## Workflow follow-up

- After the archive, check the PR's posted plan against 5.3's list.
- After the delivery, check that the first event-started sweep in troupe wrote its summary lines, and that the next
  watch run reports the counts.
- Delete `troupe-run/infra-probe-check-suite` once the probe is recorded.
