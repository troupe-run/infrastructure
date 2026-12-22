# Tasks

## 1. The evidence

- [x] 1.1 Record in `scripts/tests/fixtures/runner-capacity/`, as its README says, troupe run 50935861235's run, its
  jobs (attempt 1) and the annotations of its cancelled macOS leg and its failed `check` job (157250631677). Verify
  that the fixture shows the leg `cancelled` with no runner and no steps, and the "not acquired by Runner"
  annotation, and that `check`'s annotations carry the capacity line.
  Done 2026-12-22: `troupe-50935861235-run.json`, `-jobs.json`, `troupe-annotations-157239459247.json` and
  `-157250631677.json`, read with the README's commands, and a README row. The leg is `cancelled`, `runner_id` 0, no
  steps, annotated "The job was not acquired by Runner of type hosted even after multiple attempts"; `check`'s
  annotations carry "check (macos-latest, Python 3.15): no runner (GitHub capacity), not a test failure; ...".

## 2. One list and one sentence (design D1, D4)

- [x] 2.1 Tests first in `scripts/tests/test_runner_capacity.py`: `result_problem` for `cancelled` and `abandoned`
  (both point at "no runner (GitHub capacity)", and `abandoned`'s says what it means and never "isn't a result"),
  `failure`, empty, `timed_out` and `success` (both refused, named, with the five known). `RESULTS` holds the
  documented four and `abandoned`. See them fail.
  Done 2026-12-22: 10 new tests (the five results, `timed_out`, `success`, `skipped` and `Abandoned` refused, the
  meaning, the list); all 10 failed before 2.2 (`runner_capacity` had no `RESULTS`). Added beyond the list: no
  sentence contains `CAPACITY`, since `delivery preview` writes its sentence as an annotation `classify` reads.
- [x] 2.2 Add `RESULTS`, `ABANDONED` and `result_problem` to `scripts/runner_capacity.py`, with the runs in design
  "When GitHub reports `abandoned`" cited in the comment. The 2.1 tests pass.
  Done 2026-12-22: `uv run pytest scripts/tests/test_runner_capacity.py`: 57 passed. The module docstring says
  aggregates import `result_problem`.
- [x] 2.3 A test over the 1.1 fixture: `classify` puts the leg in `never_started` and `check` in `followers`, and
  `decide` comments on troupe#889 for a merge group. This pins design D4: an `abandoned` run takes the no-runner
  path. It passes without code changes.
  Done 2026-12-22: `test_an_abandoned_runs_leg_is_never_started_and_its_check_a_follower` and
  `test_an_abandoned_queue_run_takes_the_no_runner_path_and_tells_its_pull_request` passed before 2.2 too: the
  decision is `comment` on #889, and `rerun` posts one `gh pr comment 889`.

## 3. The infrastructure checks use it (design D2)

- [x] 3.1 `scripts/tests/test_needs_guard_tests.py`: `--result abandoned success true` fails with D1's `abandoned`
  sentence, `--result timed_out ...` fails naming `timed_out` and the five, and the `cancelled` and `failure` cases
  still say what they did. Then change `guard_tests_needed.result_problem` to hand every result but `success` and
  `skipped` to `runner_capacity.result_problem`. The file's tests pass.
  Done 2026-12-22: the abandoned, `timed_out` and empty cases failed first (6 tests); the abandoned case runs the
  script as CI does and checks its whole stderr. `guard_tests_needed.py` imports `runner_capacity` beside it.
  39 passed.
- [x] 3.2 `scripts/tests/test_delivery_preview_workflow.py`: the same cases for `result`, plus `success` with
  targets `[]` getting its own sentence. Then change `delivery_preview.result_problem` the same way. The file's tests pass.
  Done 2026-12-22: the cases live in `test_delivery_preview_workflow.py`, where the result tests already were
  (abandoned, `timed_out`, empty, `failure`'s new words, and `success` with `[]`), plus `main(["result",
  "abandoned", ...])` exiting 1 without "isn't one GitHub is known to report". 6 failed first; with the change,
  that file, `test_delivery_preview.py`, `test_runner_capacity.py` and `test_needs_guard_tests.py`: 159 passed.

## 4. `claude review completed` (design D3)

- [x] 4.1 `claude-review.yml`: the two capacity steps' `if:` also matches `abandoned`, and the completed step names
  an `abandoned` job with D3's words. Update `CAPACITY_IF` and `COMPLETED_SHA256` in
  `test_claude_review_workflow.py`. Add tests that run the completed step with `REVIEW=abandoned` (fails, naming the
  job and the meaning) and that its script carries `runner_capacity.ABANDONED`. The file's tests pass.
  Done 2026-12-22: the two capacity steps' `if:` adds `contains(needs.*.result, 'abandoned')`, and the completed
  step writes `claude review (abandoned: GitHub's result when one of them never got a runner)`. `CAPACITY_IF` and
  `COMPLETED_SHA256` updated. The new tests are in `test_claude_review_abandoned.py`, since
  `test_claude_review_workflow.py` is at its `size.allow` ceiling (195,488 of 195,584 bytes now). Against main's
  workflow 3 of its 6 failed; now all pass, and `test_claude_review_workflow.py`'s 571 pass.

## 5. Docs and the whole check

- [x] 5.1 Docs (see below): one sentence saying GitHub sometimes gives
  the checks after such a job the result `abandoned`, that they say so, and that any value GitHub isn't known to
  report fails, naming it. The docs size gate passes.
  Done 2026-12-22, in `docs/pull-requests.md` instead: `development-workflow.md` is 10 bytes under its
  `size.allow` ceiling, and the size gate refused it there. "Auto-merge"'s "No runner" item already named
  `abandoned`, and now says what the check says of it, and of an unknown result. The docs scope's size gate passes.
- [x] 5.2 The full `uv run scripts/check.py` passes, with the slot. Record its summary line here.
  Done 2026-12-22: the full check passed in commit `142051bb`'s hook, with the slot: all gates, 5540 passed, 25
  skipped, 201 s. Size: no added or grown file above 49,152 bytes (`test_claude_review_workflow.py` at 195,488,
  within its allowance).
- [x] 5.3 The pull request body names the delivered files that change (`scripts/runner_capacity.py` and
  `.github/workflows/claude-review.yml`, for troupe, website and claude-plugins: six file changes in the plan), the
  expected plan, and the troupe follow-up (design D5).
  Done 2026-12-22: infra#646's body has "Delivery" (the two files for troupe, website and claude-plugins; six
  in-place updates of `github_repository_file.guard` expected, nothing else) and "Follow-up" (troupe#892).
- [x] 5.4 Send the coordinator design D5's troupe change, for a troupe worker or a troupe issue on the board.
  Done 2026-12-22: the coordinator asked for a troupe issue; filed as troupe#892 (Task, on the board, no
  milestone), a sub-issue of #581, saying it's blocked by this pull request and its apply.

## Workflow follow-up

- Once the review is clean, archive by amending the last implementation commit, run the full check, and push. Push
  nothing after the owner approves the plan.
- After the merge and apply: check that each target's `main` has the new `runner_capacity.py`, then the troupe change
  (D5) can land.
- The pull request closes #645, #581's infrastructure sub-issue; the guard needs every pull request here to close
  one (`pr-closes-issue`), so the coordinator had #645 filed (2026-12-22). troupe#892, #581's other sub-issue, is
  blocked by #645. After the merge, check #645 is closed and Done, and comment on #581 with the pull request and the
  archived change. #581 closes, and its card goes to Done, once troupe#892 has merged too.
