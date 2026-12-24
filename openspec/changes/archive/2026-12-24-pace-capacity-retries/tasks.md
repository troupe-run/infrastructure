# Tasks

## 1. The pace in `runner_capacity.py` (design D4, D5)

- [x] 1.1 Add `IMMEDIATE_ATTEMPTS = 3` (in place of `MAX_ATTEMPTS`), `HOURLY_FOR` (24 hours) and `REST`
  (30 minutes). Add `Run.created_at` and `Run.updated_at`, parsed from the API's UTC timestamps. A missing,
  malformed or zoneless one reads as None, which counts as past the hourly re-runs: the safe side, since `Run` is
  read by auto-merge too, from payloads that may not carry them. Make `decide` say, at attempt 3 and later, that the
  hourly re-runs take over until `created_at + 24h`, or, past that, give `gh run rerun <id> -R <repo> --failed`.
  Verify with tests in
  `scripts/tests/test_runner_capacity.py`:
  - attempt 2 is re-run as "attempt 3 of 3";
  - attempt 3 of a run created at 12:15 isn't re-run, and the summary says hourly until 12:15 the next day;
  - attempt 5, 25 hours on, gives the hand command;
  - the superseded and main-push tests still pass;
  - a run with no creation time names the hand re-run, and a malformed timestamp reads as None.

  Done: `uv run pytest scripts/tests/test_runner_capacity.py` passed 70 tests on 2026-12-24. The fixture runs now
  carry `created_at` and `updated_at`, read from GitHub (fixture README).
- [x] 1.2 Make `legs` read the run for `created_at` and word the next step per design D5. If that read fails, it
  falls back to the hand re-run wording, with a warning, and still exits 0. Verify with tests:
  - attempt 1 says attempt 2 of 3;
  - attempt 3 says "re-run hourly until <time>, then by hand" with the command;
  - past 24 hours, the hand command only;
  - in a merge group, the wording as before, with #n's command (troupe's tests pin it: design D5);
  - a failed run read gives the hand wording, the warning, and exit 0;
  - before attempt 3 the run isn't read.

  Done: the same run, 2026-12-24.

## 2. The sweep (design D2, D3, D7)

- [x] 2.1 Write `scripts/runner_capacity_sweep.py`, standard library and `gh` only, on the supported Python. It
  lists, filters and re-runs in D3's order, and writes one summary line per run judged. Verify with tests in a new
  `scripts/tests/test_runner_capacity_sweep.py`:
  - troupe run 51329846292's attempt 3, replayed at 14:41, is re-run;
  - the same attempt, finished 10 minutes earlier, waits;
  - a run created 25 hours ago isn't re-run, and its line gives the hand command;
  - a run whose latest attempt had a real failure isn't re-run;
  - a `merge_group` run, this workflow's own run, an auto-merge run and a `startup_failure` aren't judged;
  - a superseded run isn't re-run;
  - a pull request's run whose pull request is closed, or whose head moved, isn't re-run;
  - a Dependabot run at attempt 1 is re-run;
  - a run at attempt 1 that the judge missed is re-run;
  - a listing with a fourth page warns;
  - a failed read of one run is a summary line, and the sweep goes on to the next;
  - a failed re-run exits 1, after judging the rest.

  Done: `uv run pytest scripts/tests/test_runner_capacity_sweep.py` passed 31 tests on 2026-12-24. They include the
  25-hour bound at attempts 1, 3 and 9, and the bound at exactly 24 hours. troupe run 51329846292's attempt 3 is a
  new fixture (fixture README).
- [x] 2.2 In `.github/workflows/rerun-capacity.yml`, add `schedule: cron "41 * * * *"` and the `sweep` job, and
  gate `judge` on `workflow_run`. The sweep job has `timeout-minutes: 10`, permissions `actions: write`,
  `checks: read`, `contents: read` and `pull-requests: read`, and a sparse checkout of both scripts with
  `persist-credentials: false`. It passes only `$GITHUB_REPOSITORY`, through env. Update the header comment. Verify
  with `scripts/tests/test_rerun_capacity_workflow.py`, which pins:
  - the triggers and each job's `if`;
  - the sweep's permissions, and no `pull-requests: write` on it;
  - its checkout paths, and no `${{ }}` in its `run`;
  - the judge's existing pins, unchanged;
  - on a schedule only the sweep runs, and on a completed run only the judge.

  Done: `uv run pytest scripts/tests/test_rerun_capacity_workflow.py` passed 59 tests on 2026-12-24. The check has
  no actionlint, so the file's YAML is checked by these tests alone, as before.

## 3. auto-merge's paced re-queue (design D6)

- [x] 3.1 In `scripts/auto_merge_requeue.py`, for a no-runner drop with 4 re-queues counted, read the record
  comment's `created_at` and `updated_at`:
  - 24 hours or more since `created_at`: write the `cap` row, as now;
  - under 60 minutes since `updated_at`: return a handled `Outcome` saying "waiting: re-queued after <time>", with
    no row written;
  - otherwise, re-queue, with a row that says "hourly, until <time>".

  The clock is injected for tests. Update the record's body to state the pace. If the file passes the size gate's
  warning, move the pace into a new `scripts/auto_merge_requeue_pace.py`. Verify with tests in a new
  `scripts/tests/test_auto_merge_requeue_pace.py`, beside `scripts/tests/test_auto_merge_requeue.py`'s:
  - #908's fifth drop 40 minutes after the 4th re-queue waits, with no row and a later run judging it again;
  - that drop at 65 minutes is re-queued, with an hourly row;
  - 24 hours on, the cap row and the command;
  - a real failure, a new push or `hold` while waiting stops it;
  - the flaky cap of 2 is unchanged;
  - the dry-run and refused rows still count.

  Done: 16 new tests, plus the existing re-queue and cause tests, passed on 2026-12-24
  (`uv run pytest scripts/tests/test_auto_merge_requeue*.py`). `auto_merge_requeue.py` is 21.9 KB, under the
  warning, so the pace stays in it. A record with no timestamps, as every existing test's is, reads as past the
  hourly re-queues.

## 4. Delivery, watch and docs

- [x] 4.1 Add `scripts/runner_capacity_sweep.py` to the guard's files in `tofu/guard_delivery.tf`, with a comment,
  and to `scripts/guard_tests_needed.py`'s guard paths. Add `rerun-capacity.yml` entries to
  `scripts/watched-schedules.json` for infrastructure, troupe, website and claude-plugins, with `max_age_days` of 1.
  Also add its row to `docs/protected-scripts.md`: protected, because it's delivered and has a write token. Verify
  that `tofu fmt` and `tofu validate` are clean, and that the guard delivery tests,
  `scripts/tests/test_needs_guard_tests.py`, the protected-scripts tests and the watch-schedules tests pass.

  Done: `tofu fmt -check` was clean, and 155 tests passed (`test_needs_guard_tests.py`,
  `test_auto_merge_protected_scripts.py`, `test_guard_delivery.py`, `test_watch_schedules.py`,
  `test_schedules_workflow.py`) on 2026-12-24. `tofu validate` runs in the full check (5.1).
- [x] 4.2 Update `docs/development-workflow.md` (runner capacity: 3 at once, then hourly for 24 hours, Dependabot
  included, then by hand) and `docs/pull-requests.md` ("Auto-merge": 4 at once, then hourly until 24 hours after the
  first, then the owner). Also update `docs/protected-scripts.md`'s row for the new script. Verify that
  `scripts/tests/test_guard_docs.py` passes, and that a `grep` for "attempt 3" or "third failure needs" finds no
  stale claim.

  Done: 8 tests passed, and a `grep` of `docs/`, README.md and CLAUDE.md for "attempt 3", "third failure needs",
  "At most 4 times" and "auto-merge then leaves" found nothing, on 2026-12-24. The protected-scripts row went in
  with 4.1.

## 5. Evidence before ready

- [x] 5.1 Run `uv run scripts/check.py` in full (with the full-check slot, load under 40). It must pass, size gates
  included, and `openspec validate pace-capacity-retries --strict` must be clean.

  Done: the first full run on 2026-12-24 failed one gate, size: `docs/development-workflow.md` was 186 bytes over its
  ceiling. The new text there was cut to fit, with no ceiling raised. The implementation commit's hook then ran the
  full check, and it passed.
- [x] 5.2 Plan: the PR body names the expected plan, one update per file per target. That's `rerun-capacity.yml` and
  `runner_capacity.py` changed, and `runner_capacity_sweep.py` created, in troupe, website and claude-plugins, with
  each target's generated `.github/guard-delivery.json` manifest updated, and nothing else.

  Done: #656's body names it: 12 file resources (3 to add, 9 to change), nothing else. It first said 9, leaving out
  the manifests. Run 51502748791's plan showed 12, as #656's comment of 2026-12-24 records. On 2026-12-24 the orchestrator chose the PR's CI plan,
  as in #601, over the owner's local plan. So checking the posted plan against that list is a Workflow follow-up
  below, done after the owner approves its run, with no push.

## Workflow follow-up

- Once the owner approves the archive push's `plan (pull request)` run, read its log and check it against 5.2's
  list: 12 file resources (4 per target: 3 updated, the manifest among them, and 1 created), and nothing else.
  Report the result in a comment on #656, not a push.

- After the delivery, check one sweep run's summary in each target (`gh run list -R troupe-run/<repo> --workflow
  rerun-capacity.yml --event schedule -L 1`). Check the first Dependabot capacity miss's re-run there too.
- After the merge, comment on #655 with the pull request and the archived change, and check that its card says Done.
