# Tasks

## 1. Before changing anything

- [x] 1.1 Probe job-level concurrency on a throwaway repository, `troupe-run/infra-probe-job-concurrency`: a
  workflow whose one job has `concurrency: {group: g, cancel-in-progress: false}` and an `if:` on a dispatch input,
  sleeping 60 s when it runs. Dispatch run, run, skip in that order, then record whether the second run still judged,
  i.e. whether the skipped run entered the group (design D4). Delete the repository afterwards. Record the run ids
  here.
  Done 2026-12-16, with a control workflow that has the same group at workflow level, dispatched in step:
  - job level: A 49798998841 success, B 49799087433 waited and then **success**, C 49799126164 skipped at once.
    A skipped job doesn't enter the group.
  - workflow level: A 49799006808 success, B 49799094241 **cancelled** with no jobs, C 49799133469 waited, then
    skipped. The skipped run displaced the one that would have run: the risk D4 removes, and the 0-job cancellations
    rerun-capacity judged.
  The repository was deleted afterwards.
- [x] 1.2 Record the measured window's events as fixtures for the tests: one `workflow_run` event per (event,
  conclusion) cell of design's table, from real runs (ids recorded), plus a `hold` and an `auto-merged`
  `pull_request_target` label event and an auto-merge run that was cancelled.
  Done: `scripts/tests/fixtures/automation-events/` (`runs.json`, 19 real runs; `labels.json`, real
  `auto-merged` and `dependencies` events and two hand-written `hold` rows, since no pull request has ever had
  `hold` added or removed; README says which is which).
- [x] 1.3 File the bug "dependabot-dispatch's label-change runs fail at startup in troupe, website and claude-plugins
  since 2026-12-03" with design's numbers, on the roadmap board, and link it here.
  Filed as https://github.com/troupe-run/infrastructure/issues/595 (bug, on the board, Todo).

## 2. rerun-capacity

- [x] 2.1 Tests first in `scripts/tests/test_rerun_capacity_workflow.py`: the pinned `if:` gains the two conditions
  (design D1), each departure is named, and the `if:` evaluated against the fixtures skips an auto-merge run and a
  `startup_failure` run, and still judges a cancelled CI run and a failed `guard` run. See them fail.
  Seen failing on the three skipped runs and the pinned `if:`: 4 failed, 37 passed.
- [x] 2.2 Change `.github/workflows/rerun-capacity.yml`'s `if:` and header comment; the tests pass.
  `uv run pytest scripts/tests/test_rerun_capacity_workflow.py`: 41 passed.

## 3. auto-merge

- [x] 3.1 Tests first in `scripts/tests/test_auto_merge_workflow.py`: the job's `if:` (design D2, D3) evaluated
  against every fixture, one test per spec scenario of "A completed run starts the evaluator only when it can change
  a verdict" and "Only a hold label change starts the evaluator", the schedule and `workflow_dispatch` always start
  it, and the concurrency is on the job, not the workflow (D4). See them fail.
  Seen failing: every evaluated case (no `if:` yet) and the pinned concurrency and `if:`.
- [x] 3.2 Change `.github/workflows/auto-merge.yml`: the job's `if:`, concurrency moved to the job, and the header
  comment's account of triggers and the backstop (D6); the tests pass.
  `uv run pytest scripts/tests/test_auto_merge_workflow.py`: 47 passed.

## 4. The dispatcher

- [x] 4.1 Tests first in `scripts/tests/test_dependabot_dispatch_workflow.py`: the auto-merge job's pinned `if:`
  gains D2 and D3; the fixtures start it exactly when they start `auto-merge.yml`'s job (one shared table of
  expectations for both files); a `dependencies` label starts neither job; Dependabot's run still starts only
  `dispatch`; nothing starts in infrastructure. See them fail.
  Seen failing: 10 failed (the pinned `if:`, two non-`hold` labels, seven runs that start nothing). The old
  dispatcher fixtures gained each run's `conclusion`, from the API.
- [x] 4.2 Change `.github/workflows/dependabot-dispatch.yml`'s auto-merge `if:` and header comment; the tests pass.
  The three workflow test files: 156 passed.

## 5. Docs and the whole

- [x] 5.1 `docs/pull-requests.md`, "Auto-merge": what starts the evaluator, that the 15-minute schedule is
  best-effort and how a pull request finished in a quiet period gets judged, with the `gh workflow run` command
  (D6). Check against #584's edits to the same section, and tell the coordinator where they meet.
  Done: a "When it runs" paragraph before "What you see", and the README's auto-merge row. rerun-capacity's skips stay
  in its workflow's header and its spec: `docs/development-workflow.md` is at its size ceiling. infrastructure#594 edits "What you see" and the re-queue paragraphs below it, so
  the two don't overlap textually (told the coordinator).
- [x] 5.2 `openspec validate quiet-automation --strict` passes; `uv run scripts/check.py` passes (full check, through
  the coordinator's slot).
  Strict validation passes. The full check, run by 1561f0c6's commit hook: all gates passed, 5210 passed, 25
  skipped.

## Workflow follow-up

- The PR's plan shows the delivery of `rerun-capacity.yml` and `dependabot-dispatch.yml` to troupe, website and
  claude-plugins, one change per file per target, and nothing else. The owner approves it.
- After the merge and the apply, measure the first full UTC day with the same scripts and post before and after on
  #590.
