# Tasks

## 1. The evidence

- [ ] 1.1 Record in `scripts/tests/fixtures/runner-capacity/`, as its README says, troupe run 50935861235's run, its
  jobs (attempt 1) and the annotations of its cancelled macOS leg and its failed `check` job (157250631677). Verify
  that the fixture shows the leg `cancelled` with no runner and no steps, and the "not acquired by Runner"
  annotation, and that `check`'s annotations carry the capacity line.

## 2. One list and one sentence (design D1, D4)

- [ ] 2.1 Tests first in `scripts/tests/test_runner_capacity.py`: `result_problem` for `cancelled` and `abandoned`
  (both point at "no runner (GitHub capacity)", and `abandoned`'s says what it means and never "isn't a result"),
  `failure`, empty, `timed_out` and `success` (both refused, named, with the five known). `RESULTS` holds the
  documented four and `abandoned`. See them fail.
- [ ] 2.2 Add `RESULTS`, `ABANDONED` and `result_problem` to `scripts/runner_capacity.py`, with the runs in design
  "When GitHub reports `abandoned`" cited in the comment. The 2.1 tests pass.
- [ ] 2.3 A test over the 1.1 fixture: `classify` puts the leg in `never_started` and `check` in `followers`, and
  `decide` comments on troupe#889 for a merge group. This pins design D4: an `abandoned` run takes the no-runner
  path. It passes without code changes.

## 3. The infrastructure checks use it (design D2)

- [ ] 3.1 `scripts/tests/test_needs_guard_tests.py`: `--result abandoned success true` fails with D1's `abandoned`
  sentence, `--result timed_out ...` fails naming `timed_out` and the five, and the `cancelled` and `failure` cases
  still say what they did. Then change `guard_tests_needed.result_problem` to hand every result but `success` and
  `skipped` to `runner_capacity.result_problem`. The file's tests pass.
- [ ] 3.2 `scripts/tests/test_delivery_preview.py`: the same cases for `result`, plus `success` with targets `[]`
  getting its own sentence. Then change `delivery_preview.result_problem` the same way. The file's tests pass.

## 4. `claude review completed` (design D3)

- [ ] 4.1 `claude-review.yml`: the two capacity steps' `if:` also matches `abandoned`, and the completed step names
  an `abandoned` job with D3's words. Update `CAPACITY_IF` and `COMPLETED_SHA256` in
  `test_claude_review_workflow.py`. Add tests that run the completed step with `REVIEW=abandoned` (fails, naming the
  job and the meaning) and that its script carries `runner_capacity.ABANDONED`. The file's tests pass.

## 5. Docs and the whole check

- [ ] 5.1 `docs/development-workflow.md`, "A job that never got a runner": one sentence saying GitHub sometimes gives
  the checks after such a job the result `abandoned`, that they say so, and that any value GitHub isn't known to
  report fails, naming it. The docs size gate passes.
- [ ] 5.2 The full `uv run scripts/check.py` passes, with the slot. Record its summary line here.
- [ ] 5.3 The pull request body names the delivered files that change (`scripts/runner_capacity.py` and
  `.github/workflows/claude-review.yml`, for troupe, website and claude-plugins: six file changes in the plan), the
  expected plan, and the troupe follow-up (design D5).
- [ ] 5.4 Send the coordinator design D5's troupe change, for a troupe worker or a troupe issue on the board.

## Workflow follow-up

- Once the review is clean, archive by amending the last implementation commit, run the full check, and push. Push
  nothing after the owner approves the plan.
- After the merge and apply: check that each target's `main` has the new `runner_capacity.py`, then the troupe change
  (D5) can land.
- The pull request is "part of #581", not "closes": #581's troupe aggregator is the follow-up's (design D5). After
  the merge, comment on #581 with the pull request and the archived change. It closes, and its card goes to Done,
  when the troupe pull request merges.
