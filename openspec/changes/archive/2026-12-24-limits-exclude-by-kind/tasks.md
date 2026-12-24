# Tasks

## 1. What must stay the same, first

- [x] 1.1 Keep main's plan step as `scripts/tests/fixtures/claude_review/plan-before-649.txt`, extracted from the
      workflow's `run` byte for byte. Add the differential tests in a new
      `scripts/tests/test_claude_review_kinds.py` (`test_claude_review_workflow.py` has 96 bytes left under its
      ceiling): old and new `listed_kind` over every tracked path in this repository, plus the paths the specs name.
      Verify they pass on the unchanged workflow (done: `plan-before-649.txt` hashes to main's pin b8662186; the differential test in `test_claude_review_kinds.py` passed on the unchanged step. #542's differential tests in `test_claude_review_generated.py` now compare against this fixture, not the current step, so they keep proving #542's invariant: 54 passed)

## 2. Auto-merge: typed exclusions and a test line cap (D1, D2)

- [x] 2.1 In `scripts/auto_merge_config.py`, add `max_test_lines` to `LIMIT_KEYS`, and refuse a `generated` or `prose`
      glob that names no kind (D1's rule). Tests in `test_auto_merge_config.py` (or a new file if it nears its
      ceiling): `**/fixtures/**`, `docs/*`, `**/test_*` and `*.*` each fail naming the key and the glob, and
      `**/fixtures/**/*.json`, `tsconfig*.json` and `LICENSE` pass. Verify each test fails before the change and
      passes after.
- [x] 2.2 In `size()`, compare the test lines with `max_test_lines` and report `(+N/1600 test)`. Tests for the spec's
      scenarios: 1,442 test lines and no source holds; 500 source and 1,700 test fails with `test lines 1700 > 1600`.
      Verify they fail on main and pass here.
- [x] 2.3 In `auto-merge.toml`, type `generated` and `prose` as D1 lists them, add `max_test_lines = 1600`, and
      rewrite the comments above `tests` that say "no cap". Verify the config test for the delivered defaults (800,
      1,600, 30, 15, 40) and the committed-config tests pass, and the spec's scenarios hold: fixture JSON is left
      out, and `fixtures/hooks/check.py`, `openspec/changes/x/split_tests.py` and `docs/build.py` count (done in `test_auto_merge_config.py` (18 KB): on main's sources, all 12 cases of `test_an_exclusion_that_names_no_kind_fails` failed; here they pass, as do the bad-key cases for `max_test_lines` and `lockfiles`) (done in a new `test_auto_merge_limits_by_kind.py`: on main, the two test-cap tests failed; here they pass, and troupe#735's replay reports `(+1442/1600 test)`) (done: the committed limits read `Limits(800, 1600, 30, 15, 40)`. `test_the_committed_exclusions_leave_out_data_and_prose_and_count_code` failed on main and passes here. Auto-merge test files: 361 passed)

## 3. Lock and state files only beside their owners (D3)

- [x] 3.1 Add `[defaults.lockfiles]` to the config: parsed strictly, with each owner glob typed. Add `GitData.names()`
      and implement it in `Clones` with `git ls-tree --name-only -z`, cached per folder and revision (the cache's test lists a folder again with the clone removed). Drop the lock
      file globs from `generated`. In `size()`, leave a lock file out only when its owner is beside it, at the head,
      or at the merge base for a removed file. Tests: `uv.lock` beside `pyproject.toml` is left out; `scripts/x/uv.lock`
      with no owner counts 900 lines; a deleted lock file whose owner was deleted too is left out; `names()` on a
      real bare clone lists a folder without fetching blobs. Verify they fail on main and pass here.
- [x] 3.2 In the plan step, make `REVIEW_SKIP` a dict from name to owner glob, and skip a file only when its folder,
      listed with `git ls-tree` at `HEAD` (or `HEAD^1` for a deleted file), holds a match. Tests in
      `test_claude_review_kinds.py` for each of the delta's skip list scenarios: a lock file beside its owner, the
      `tofu/` pair, a lock file's name away from its owner, and a deleted lock file and its owner. Move the plan
      step's pin. Verify they fail on main's step and pass on this one.
- [x] 3.3 Add a test that reads `REVIEW_SKIP` from the workflow and fails unless it equals `[defaults.lockfiles]`.
      Verify it fails when one pair is changed on either side, then passes (done: on main, the tests for a lock file away from its owner, for Terraform's files and for a lock file whose owner is deleted failed; here they pass. A deleted lock file whose owner was deleted with it is left out, as on main. `test_a_clone_lists_a_folder_s_files_only` runs `Clones.names` on a real bare repository, which lists only the folder's own files; that no blob is fetched follows from `ls-tree` reading trees, and isn't tested. The four Dependabot tapes that change a lock file gained real `GIT names` answers from fresh clones, noted in provenance.json) (done: on main's step, the away-from-owner and owner-deleted tests failed; here they pass, with the beside-owner, `tofu/` and deleted cases. The pin moved to f6ab0825. `test_claude_review_workflow.py`: 544 passed; the skip-list and kinds tests moved to the new file, leaving it 3 KB under its ceiling) (done: the agreement test failed with `package-lock.json`'s owner changed in `auto-merge.toml`, failed with it changed in the workflow, and passed with both restored)

## 4. The review's kinds (D4)

- [x] 4.1 In `KINDS`, replace the `openspec` top directory with `.yaml` under `openspec/`, replace the `LICENSE`
      prefix with exact names, and remove the suffixless fixtures rule. Tests for each delta scenario:
      `openspec/changes/x/move_tests.py`, `LICENSE.py`, `LICENSE_check.sh` and `fixtures/claude/stream-error` count
      as source and test; `LICENSE`, `LICENSE.txt` and `openspec/changes/x/.openspec.yaml` are prose. Verify they
      fail on main's step and pass on this one.
- [x] 4.2 Rerun 1.1's differential test. Verify the only paths whose kind changed are the ones D4 names, and
      that this repository's four suffixless fixtures are among them. Update the test's expected differences to that
      list (done: on main's step, the five cases for code under openspec, `LICENSE.py`, `LICENSE_check.sh`, `LICENSE-CONTENT` and a suffixless fixture failed; here all 32 kinds cases pass) (done: the paths that moved are exactly those `moved_by_d4` names, among them this repository's four `openspec-strict` fixtures. All are now source and test, except `openspec/changes/x/test-kinds.json`, which is data. website's root `LICENSE-CONTENT` becomes source and test too)

## 5. Docs

- [x] 5.1 Update `docs/pull-requests.md`'s limits paragraph (typed exclusions, 1,600 test lines, lock files beside
      their owners) and the review section of `docs/development-workflow.md` (skip list and kinds; 572 bytes of
      headroom, so trim to fit, never raise its ceiling). Verify the size, prose and guard-docs gates pass in 6.3's
      run (done: `docs/development-workflow.md` is 74,270 bytes against its 74,752 ceiling. The full check's size, prose and guard-docs gates failed once, because `test_guard_docs` pinned the old skip-list wording, which moved to the new phrase; then all gates passed, in 98649af8's hook)

## 6. Verify

- [x] 6.1 Run `openspec validate limits-exclude-by-kind --strict` and verify it passes (valid)
- [x] 6.2 Run the delivery preview for troupe, website and claude-plugins
      (`uv run scripts/delivery_preview.py run --target <name>`, telling the coordinator first). Verify each passes
      and `changed` names only `.github/workflows/claude-review.yml` (all three passed: website's 104 check.py tests, claude-plugins' likewise, and troupe's 1,448 tests in 117s with the troupe slot; each `changed` names only `.github/workflows/claude-review.yml`)
- [x] 6.3 With the coordinator's slot, run `uv run scripts/check.py` and verify every gate passes (all gates passed: 5,715 tests, in 98649af8's hook, 450s)
- [x] 6.4 The PR body names the expected plan: `.github/workflows/claude-review.yml` changing in troupe, website and
      claude-plugins, one change for each target, and nothing else. Verify the body says so before marking it ready (done: #657's body, under "Plan")

## Workflow follow-up

- Draft PR closing #649, #650 and #651; act on Claude's review; archive into the last implementation commit; run the
  full check again, since the size gates measure `openspec/specs`.
- Check CI's posted plan against 6.4's expectation. The owner approves the plan and queues the PR by hand, because
  `auto-merge.toml` is protected.
- After the merge: check the three issues are closed and their cards say Done.
