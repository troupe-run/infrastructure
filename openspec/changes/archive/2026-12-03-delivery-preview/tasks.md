# Tasks

## 1. Evaluating the delivery

- [x] 1.1 Write `scripts/delivery_preview.py deliveries [--from REV]` (design D1): the scratch-module evaluation of
  `guard_delivery.tf`'s and `dependabot.tf`'s locals, returning each target's files with content and source mode.
  Verify with tests that its result for `troupe` and `website` names every file in that target's evaluated
  `guard-delivery.json` plus the list itself, and that `--from` on an older revision (one before
  `runner_capacity.py` was delivered) leaves that file out.
- [x] 1.2 Move `test_delivery_targets.py`'s fixture onto the script. Verify the file's tests pass unchanged in what
  they assert.

## 2. Comparing and overlaying

- [x] 2.1 Write the change set (design D2): changed (content or mode) and dropped files against a target tree.
  Verify with tests over temporary target trees: identical (unchanged), one byte different, a mode different, a
  file the old list names and the new one doesn't (dropped), and a target with no `guard-delivery.json` yet.
- [x] 2.2 Write `run` (design D3): clone or `--target-dir`, `--target-ref`, overlay, run
  `uv run scripts/check.py --delivery`, and the three outcomes with their exact messages. Verify with tests on
  temporary git repositories with stub `check.py` files that exit 0, exit 3, reject `--delivery` with a usage error,
  and are missing. Check the messages, the exit codes, the `::error::` line under `GITHUB_ACTIONS=true` (and its
  absence without it), and that an unchanged target runs nothing.
- [x] 2.3 Write `changed`: the JSON list of changed targets for the matrix. Verify with tests for none, one and both
  changed, and for an evaluation that fails (non-zero exit, never an empty list).
- [x] 2.4 Make it pass the repository's bar. Verify `uv run scripts/check.py` passes.

## 3. CI

- [x] 3.1 Add the `deliveries`, `delivery-preview` and `delivery-preview-result` jobs to `ci.yml` (design D4).
  Verify with a workflow test that pins: skipped on a draft; runs on merge_group and push; the matrix comes from
  `deliveries`; the result job's `if: always()` and its capacity step; nothing from the event reaches `run:` except
  through `env:`.
- [x] 3.2 Add `delivery preview` to infrastructure in `tofu/required-checks.json` (design D5). Verify the required
  checks test passes and `tofu validate` is clean. The plan is evidence on the PR, for the owner to approve.

## 4. Docs

- [x] 4.1 Add "The delivery preview" to `docs/development-workflow.md`: what runs and when, the target's entry-point
  contract, reading a failure, replaying a delivery locally, and the merge order with the targets. Link it from
  "Where the guard comes from". Verify the docs tests pass.

## 5. Evidence

- [x] 5.1 Replay today's breaks (design D7) with troupe#622's `--delivery` (troupe#629). #456's and #458's deliveries
  against troupe just before each lands fail naming troupe, with `test_python_versions.py` in the log. An older
  delivery on troupe#629's tip, which changes and removes files, passes. Verify by recording the commands and outputs
  in the PR description.
- [x] 5.2 After troupe's and website's entry points merge, mark the PR ready. Verify `delivery preview` passes on
  the PR's own run.
