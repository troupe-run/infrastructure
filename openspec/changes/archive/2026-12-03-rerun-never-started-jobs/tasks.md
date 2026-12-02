# Tasks

## 1. Recognising a job that never started

- [x] 1.1 Copy real payloads into `scripts/tests/fixtures/runner-capacity/`: the jobs list and annotations of
  infrastructure run 46762302993 (a never-started macOS leg), troupe run 46865431013 (a merge-queue run), a
  superseded run ("higher priority waiting request"), and a run cancelled before its matrix expanded (troupe
  45962557872). Verify each file is a GitHub response, not hand-written: a `gh api` command that reproduces it is
  recorded in the fixtures' README.
- [x] 1.2 Write `scripts/runner_capacity.py`'s rule (design D1, D2): classify one attempt's jobs into passed,
  skipped, never-started and other. Verify with tests over the fixtures for each spec scenario of "A job never
  started only when GitHub says it couldn't get a runner", including an annotation read that fails and a Linux job
  that meets all four conditions.

## 2. Re-running and reporting a run

- [x] 2.1 Write the re-run decision (design D4) as a pure function of the run, its jobs and the newest run number,
  returning the action and the reason. Verify with tests for each scenario of "A run whose only failures never
  started is re-run" and "A run is re-run at most to its third attempt, and only while it's the newest": one leg, a real failure beside it, attempt 3, a superseded run,
  main's push, another workflow, and a merge_group run.
- [x] 2.2 Write the merge-queue comment (design D5): parse the pull request number from `gh-readonly-queue/<base>/
  pr-<n>-<sha>`, and build the comment text with the re-queue command and the run's link. Verify with tests for the
  #608 scenario, a real failure (no comment), and a branch name that doesn't parse (no comment, summary says why).
- [x] 2.3 Write the `rerun` entry: read the run, its attempt's jobs, and the cancelled runnerless jobs'
  annotations through `gh api`, act, and write the summary. Verify with tests that stub `gh` and check the exact
  calls made (re-run, comment, or neither) and the summary text.
- [x] 2.4 Write the `legs` entry (design D6): one `::error::` line per never-started job in the current run's
  attempt, with the next step, always exiting 0. Verify with tests for a pull request run at attempt 1, attempt 3,
  a merge_group run, a run with no never-started jobs (prints nothing), and an API read that fails (says so, exits 0).
- [x] 2.5 Make it pass the repository's bar: `mypy --strict`, ruff, the Windows type-check of delivered Python, and
  coverage and complexity gates. Verify `uv run scripts/check.py` passes.

## 3. The workflow and the aggregates

- [x] 3.1 Add `.github/workflows/rerun-capacity.yml` (design D3): `workflow_run` on `["*"]`, `completed`, skipping
  successes, skips and its own runs; default-branch checkout; `actions: write`, `pull-requests: write`,
  `checks: read` on its one job; the delivered-file source note. Verify with a workflow test (as
  `test_dependabot_dispatch_workflow.py` does) that pins the trigger, the `if:`, the permissions, and that nothing
  from the event reaches a `run:` except through `env:`.
- [x] 3.2 In ci.yml's `guard tests`, add the `legs` step before "The legs' result" when the legs didn't pass or
  skip, give the job `actions: read` and `checks: read`, and change `guard_tests_needed.py`'s `cancelled` message to
  point at the capacity lines. Verify with `test_ci_workflow.py` and `test_needs_guard_tests.py` additions.
- [x] 3.3 In claude-review.yml's `claude review completed`, add the same step when any of its needs didn't pass or
  skip, with `actions: read` and `checks: read`. Verify with a `test_claude_review_workflow.py` addition.

## 4. Delivery and docs

- [x] 4.1 Add both files to `guard_files` in `tofu/guard_delivery.tf` and to `guard_tests_needed.py`'s
  `DEPENDS_ON`. Verify `test_delivery_targets.py` and `test_needs_guard_tests.py` pass, and that `tofu validate`
  and the local plan show the two new files for troupe and website and nothing else.
  Result (local plan at 123eafe, 2026-12-02): "4 to add, 6 to change, 0 to destroy". Added:
  `rerun-capacity.yml` and `runner_capacity.py` in troupe and website. Changed, as expected:
  - each one's `.github/guard-delivery.json`, which now lists the two files;
  - each one's delivered `claude-review.yml` (design D8);
  - each one's Dependabot config, which now excludes the new delivered workflow.

  Nothing else changed.
- [x] 4.2 docs/development-workflow.md: what a never-started job is, what is re-run (and what isn't), the
  merge-queue comment, and that a dropped entry still needs the owner's re-queue. Verify `test_guard_docs.py` passes.
- [x] 4.3 Run `uv run scripts/check.py` on the finished branch and record the result.
  Result: the branch was folded into one commit and rebased onto main at f9fcb18 (#456, `uv run` pinned). The
  guard's pre-commit check of that commit passed every gate; a commit is refused otherwise. Before the rebase,
  every commit's check passed (123eafe: 4,378 tests, 26 skipped for no pwsh and Linux-only mutation tests; c731a9f:
  4,383).

## Workflow follow-up

- Draft PR `Closes #454`; act on Claude's review; mark ready; owner approves the PR plan run.
- Archive on the branch before merging (`/openspec-archive-change`).
- After the merge, the owner approves main's plan. Then check that troupe and website got delivery commits for
  both files, and watch the first never-started job in any repository get re-run (or a queue drop get its comment).
- The troupe follow-up for the orchestrator to file: troupe's `check` aggregate (`scripts/check_result.py`) calls
  `runner_capacity.py legs` before deciding, with `actions: read` and `checks: read`.
