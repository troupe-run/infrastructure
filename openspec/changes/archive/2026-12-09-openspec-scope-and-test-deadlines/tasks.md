# Tasks

## 1. The size gate runs on OpenSpec commits (#547)

- [x] 1.1 Add a test, named for what it checks, that no tracked file the size gate measures is in `[skip]` (spec
  scenario "A measured path is skipped"; design D2). Verify it fails on the current declaration, naming a main spec and
  `openspec/**`. Done: `test_no_file_the_size_gate_measures_is_skipped` failed on the old declaration, listing 39
  files, among them `openspec/specs/development-workflow/spec.md`, skipped by `openspec/**`.
- [x] 1.2 In `scripts/check-paths.toml`, replace `[skip] paths = ["openspec/**"]` with `[scopes.openspec]` covering
  `openspec/**`, and rewrite the comment above it to say why (the size gate measures the specs and active changes; no
  test is tagged, so only the gates run). Verify 1.1's test passes and `uv run pytest scripts/tests/test_guard_check_paths.py`
  passes. Done: it passes, with the 131 other tests in the file.
- [x] 1.3 Verify the guard's decision on the real declaration: `printf 'openspec/specs/quality-gates/spec.md\n' | uv run scripts/guard.py check-scope`
  answers the `openspec` scope, not `none`. Done: `scope=openspec`, `check-args=--scope openspec`.
- [x] 1.4 Verify spec scenario "An archive commit grows a main spec past its ceiling" end to end, in a scratch copy of
  the working tree, not the branch: grow a main spec past its `[size.allow]` ceiling, run
  `uv run scripts/check.py --scope openspec`, and record that the size gate fails naming the spec, and how long the
  scoped check took. Done in the working tree rather than a copy, restored afterwards each time (a copy would need its
  own environment). Grown to 104,488 bytes, `check.py --scope openspec` failed: "size: FAIL
  openspec/specs/development-workflow/spec.md: grew from 102,486 to 104,488 bytes, above its ceiling of 103,424", in
  9.7 s at a load of 55. Once the declaration was committed (c14f76ab), staging the same spec and committing: "guard:
  only openspec/** is staged; running scripts/check.py --scope openspec instead of the full check", then "guard:
  commit-checks: the size gate failed", refused in 5 s.
- [x] 1.5 In `docs/development-workflow.md`, change "This repository skips `openspec/**`" to say it scopes it, with no
  growth of the file (it's 1 byte under its ceiling). Verify with `wc -c` and the size gate. Done: 99,327 to 99,298
  bytes. The section's example also skipped `openspec/**` under "no test reads these": it now skips
  `openspec/changes/archive/**` under "no gate reads these", and the table's skip row no longer quotes that entry.
  The tests tagged `docs` pass (8).

## 2. A measured deadline for subprocess property tests (#545)

- [x] 2.1 Add the conftest check (design D4) and its tests, each in a throwaway pytest project: a Hypothesis test
  that starts `git` on the default deadline fails, naming `SUBPROCESS_DEADLINE`; one with that deadline passes; one
  that starts nothing passes. Verify the first fails before the check exists and all three pass after. Done:
  `scripts/tests/subprocess_deadline.py` and `test_subprocess_deadline.py` (a fourth test: a test without Hypothesis
  may start processes). With the check switched off, the default-deadline test failed and the other three passed;
  with it on, all four pass.
- [x] 2.2 Verify the check catches the force-push test as it is now: run it and record the failure. Done: it failed
  with "test_every_force_is_judged_and_no_ordinary_push_is started 442 subprocesses on Hypothesis's default deadline,
  which load alone can exceed (#545). Fix: add `@settings(deadline=SUBPROCESS_DEADLINE)`, imported from
  subprocess_deadline." The nested-commands test, on `deadline=None`, passed.
- [x] 2.3 Add `SUBPROCESS_DEADLINE` to `scripts/tests/subprocess_deadline.py` with the docstring design D3
  describes, and use it in `test_every_force_is_judged_and_no_ordinary_push_is`. Verify the test passes, and that every Hypothesis test in
  `scripts/tests/` passes the check (`uv run pytest scripts/tests -k <the files with @given>`). Done: the eleven files
  with `@given`, and the new test file, ran with the check loaded: 1543 passed, 14 skipped (no pwsh), at a 1-minute
  load of 22-55.

## 3. Evidence

- [x] 3.1 Run the full check (`uv run scripts/check.py`) after archiving, and confirm `git diff --name-only origin/main`
  lists no delivered file (`tofu/guard_delivery.tf`'s list) and nothing under `tofu/`. Done: after archiving and
  syncing `quality-gates`, the full check printed "check: all gates passed" (tests in 270.8 s, at a 1-minute load of
  122, force-push property test included). The diff lists `docs/`, `openspec/`, `scripts/check-paths.toml` and
  `scripts/tests/` files only: nothing delivered and nothing under `tofu/`.
- [x] 3.2 Record `scripts/plan_needed.py`'s answer for the branch's changed paths, and why. Done: `plan=true`, from
  `scripts/check-paths.toml` alone (it isn't on the never-read list; every other changed path is under `docs/`,
  `openspec/` or `scripts/tests/`, which are). No changed path is under `tofu/` or among the delivered files, so the
  plan should show no changes and no target in `guard_targets` sees one.

## Found in CI

- [x] 4.1 CI's `check` leg failed `test_a_hypothesis_test_starting_git_on_the_default_deadline_fails` on 9c42fd11:
  with `CI` set, Hypothesis loads its `ci` profile (deadline `None`), so the throwaway project's test ran with no
  deadline and passed. Reproduced locally with `CI=true` (1 failed, 3 passed). The throwaway project now loads the
  `default` profile, and `subprocess_deadline.py`'s docstring says the check bites only where the default profile
  applies. Done: `CI=true` and unset, the file's four tests pass.
- [x] 4.2 Claude's review of 5de1613d (nit): two statements outside the diff still said this repository skips
  `openspec/**`. `pyproject.toml`'s comment on ruff's `extend-exclude` now gives the reason that still holds
  (run-checks-by-path D9: formatting code blocks in specs and designs is worth nothing), and development-workflow's
  scenario "Only skipped paths are staged" names a hypothetical declaration, as its neighbours do, instead of this
  repository's file. A wording change only, so no delta. Done: `openspec validate development-workflow --type spec
  --strict` passes, and the spec shrinks from 102,486 to 102,458 bytes.
