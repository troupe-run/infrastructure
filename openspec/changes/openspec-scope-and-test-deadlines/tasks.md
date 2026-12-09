# Tasks

## 1. The size gate runs on OpenSpec commits (#547)

- [ ] 1.1 Add a test, named for what it checks, that no tracked file the size gate measures is in `[skip]` (spec
  scenario "A measured path is skipped"; design D2). Verify it fails on the current declaration, naming a main spec and
  `openspec/**`.
- [ ] 1.2 In `scripts/check-paths.toml`, replace `[skip] paths = ["openspec/**"]` with `[scopes.openspec]` covering
  `openspec/**`, and rewrite the comment above it to say why (the size gate measures the specs and active changes; no
  test is tagged, so only the gates run). Verify 1.1's test passes and `uv run pytest scripts/tests/test_guard_check_paths.py`
  passes.
- [ ] 1.3 Verify the guard's decision on the real declaration: `printf 'openspec/specs/quality-gates/spec.md\n' | uv run scripts/guard.py check-scope`
  answers the `openspec` scope, not `none`.
- [ ] 1.4 Verify spec scenario "An archive commit grows a main spec past its ceiling" end to end, in a scratch copy of
  the working tree, not the branch: grow a main spec past its `[size.allow]` ceiling, run
  `uv run scripts/check.py --scope openspec`, and record that the size gate fails naming the spec, and how long the
  scoped check took.
- [ ] 1.5 In `docs/development-workflow.md`, change "This repository skips `openspec/**`" to say it scopes it, with no
  growth of the file (it's 1 byte under its ceiling). Verify with `wc -c` and the size gate.

## 2. A measured deadline for subprocess property tests (#545)

- [ ] 2.1 Add the conftest check (design D4) and its `pytester` tests: a Hypothesis test that starts `git` on the
  default deadline fails, naming `SUBPROCESS_DEADLINE`; one with that deadline passes; one that starts nothing passes.
  Verify the first fails before the check exists and all three pass after.
- [ ] 2.2 Verify the check catches the force-push test as it is now: run it and record the failure.
- [ ] 2.3 Add `SUBPROCESS_DEADLINE` to `scripts/tests/conftest.py` with the comment design D3 describes, and use it in
  `test_every_force_is_judged_and_no_ordinary_push_is`. Verify the test passes, and that every Hypothesis test in
  `scripts/tests/` passes the check (`uv run pytest scripts/tests -k <the files with @given>`).

## 3. Evidence

- [ ] 3.1 Run the full check (`uv run scripts/check.py`) after archiving, and confirm `git diff --name-only origin/main`
  lists no delivered file (`tofu/guard_delivery.tf`'s list) and nothing under `tofu/`.
- [ ] 3.2 Record `scripts/plan_needed.py`'s answer for the branch's changed paths, and why.
