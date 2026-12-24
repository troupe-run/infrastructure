# Tasks

## 1. The exports (design D2)

- [ ] 1.1 `scripts/runner_capacity.py`: add `leg_line(name: str, then: str) -> str`, the escaped
  `::error::{name}: {CAPACITY}; {then}` line, and make `legs` print with it. Verify in
  `scripts/tests/test_runner_capacity.py`:
  - `leg_line` pins today's wording for a pull request's attempt 1 and for a merge group's #608;
  - `legs`' output for both is `leg_line(...)` of `next_step(...)`, unchanged from today's text.
- [ ] 1.2 `scripts/guard.py`: add `hooks_activated(configured: str | None) -> str`, which `activate_hooks` uses. Verify
  in the guard's activation tests:
  - its wording for an unset and for a different `core.hooksPath`;
  - `activate_hooks`' notice is unchanged.
- [ ] 1.3 `scripts/quality_gates.py`: rename `_size_problem` to `size_problem`, unchanged. Verify that the size tests
  pass, and that one asserts `size_result`'s problem equals `size_problem(...)`.
- [ ] 1.4 `scripts/guard_pytest.py`: add `report_text(found: Sequence[str]) -> str`, the `guard: `-prefixed lines the
  teardown report holds, and use it. Verify that its test pins the text and that the plugin's report equals it.

## 2. The rule (design D3, D4, D6, D7)

- [ ] 2.1 Write `scripts/guard_wording.py`, standard library only:
  - the test-file test;
  - string extraction, without docstrings and with f-string parts;
  - the 4-word runs;
  - the own-code exclusion;
  - the enclosing name;
  - `REFUSES = False`;
  - a function from (test paths, reader, delivered list, own sources) to a list of flags, each with its `Decision`
    text.

  Verify in a new `scripts/tests/test_guard_wording.py`:
  - troupe's merge-group assertion is flagged with `next_step` and the shared run;
  - the same expectation built with `leg_line(..., next_step(...))` isn't;
  - a docstring quoting a delivered sentence isn't;
  - a 3-word copy isn't;
  - a run the target's own `check.py` also holds isn't;
  - a copy of a module-level constant names the constant;
  - a copy from a method names `Class.method`;
  - a copy from a private function says it's private, and names the way to a public one;
  - a delivered file isn't judged as a test;
  - a repository with no delivered list gets no flag;
  - a file that doesn't parse is skipped, with a note.
- [ ] 2.2 Add the module to `GUARD_MODULES` in `scripts/guard_facts.py` and to `guard_files` in
  `tofu/guard_delivery.tf`. Verify that the test that checks the two agree passes.

## 3. Running it (design D5)

- [ ] 3.1 The commit hook (`run_pre_commit`): flag the staged test files, reading the index, and print each warning to
  stderr while the commit goes ahead. Verify with a hook test in a temporary receiving repository:
  - a staged copying test commits and prints the warning;
  - a commit with no test file reads no delivered file.
- [ ] 3.2 The `guard` check (`run_ci`): flag the range's changed test files at the head, as `::warning::` lines, and
  pass. Verify with a range test, plus one that a refusing `REFUSES` (patched) fails the check under
  `delivered-wording`.
- [ ] 3.3 Measure it on the three targets' `main`, with each target's own test files and delivered list. Record:
  - every flag, and whether each is one of the survey's pins (design, Context) or a false positive;
  - the time on the largest target.

  Expected: the survey's 4-word-or-longer pins are flagged, with no false positives, in well under a second. Fix the
  matcher for any false positive, or bring it to the orchestrator if it can't be told apart.

## 4. The docs

- [ ] 4.1 `docs/development-workflow.md`:
  - a section, "Testing a delivered script in a target": test the wiring and the case, build delivered text from a
    constant or a function called with the test's values, never copy it, and the exact wording is tested here;
  - the `delivered-wording` row in the rule table, saying it warns;
  - a line in "When it fails" under the delivery preview, pointing to the new section.

  Verify that `uv run scripts/check.py`'s docs checks pass.

## 5. This pull request

- [ ] 5.1 The full check passes, with the slot (`#658 slot: request`).
- [ ] 5.2 A draft pull request, "part of #658" (not a closing word). Its body names the expected plan: for each of
  troupe, website and claude-plugins, one new file (`scripts/guard_wording.py`) and changes to:
  - `scripts/guard.py`, `scripts/guard_facts.py`, `scripts/guard_range.py`, `scripts/guard_pytest.py`;
  - `scripts/runner_capacity.py`, `scripts/quality_gates.py`;
  - `.github/guard-delivery.json`.

  Every `delivery preview (<target>)` passes.
- [ ] 5.3 The review is clean, the archive is amended into the last commit, it's marked ready, and the plan matches
  5.2.

## 6. troupe pull request (a worker of its own, after this change's apply)

Hand-over: in troupe-run/troupe, make troupe's tests build delivered wording from the delivered scripts
(infrastructure#658; docs/development-workflow.md, "Testing a delivered script in a target"). It's part of #658, not
its close. Change only tests, and check meaning, not sentences:

- [ ] 6.1 `scripts/tests/unit/test_capacity_legs.py`:
  - drop the retyped `CAPACITY` literal (line 28);
  - expect `runner_capacity.leg_line("check (macos-latest, Python 3.14)", runner_capacity.next_step(runner_capacity.Leg(REPOSITORY, RUN_ID, 1, event, head_branch), now))`
    plus `"\n"`, for the pull request case and the merge group case;
  - keep the `rerun` POST and the `pr comment 608` assertions.
- [ ] 6.2 `scripts/tests/unit/test_check_result.py` (lines 47, 49, 60, 70, 71, 78): expect
  `runner_capacity.result_problem("the legs'", result)` in the reason, in place of the typed sentences and the
  negative `"known to report" not in` pin.
- [ ] 6.3 `scripts/tests/integration/test_check_result_integration.py` (lines 40-41):
  - the start is `"check: failed, "` (troupe's own) followed by `result_problem("the legs'", "abandoned")`;
  - `runner_capacity.NO_RUNNER` replaces the typed `"no runner (GitHub capacity)"`.
- [ ] 6.4 `scripts/tests/integration/test_check_activation.py` (lines 22-24, 31): `guard.HOOKS_PATH` for `".githooks"`,
  and `guard.hooks_activated(<the value before>)` in the notice.
- [ ] 6.5 `scripts/tests/integration/test_size_limits_integration.py` (lines 48-51):
  `[quality_gates.size_problem("contributing/releasing.md", BEFORE, AFTER, 49152, False)]`.
- [ ] 6.6 `scripts/tests/unit/test_check_scope.py` (lines 105-106): expect the text of the `CheckPathsError` that
  `guard.check_paths(<the same bad declaration>)` raises (`.decision().text()`), in the message.
- [ ] 6.7 `scripts/tests/integration/test_guard_pytest_workers.py` (lines 80-84, 191-194): build each expected line
  with `guard_pytest.report_text(guard.tag_violations(guard.TestReads(<nodeid>, <tags>, <reads>), guard.check_paths(<the declaration>)))`.
  Match the report lines exactly, not by fnmatch on the sentence.
- [ ] 6.8 `scripts/tests/unit/test_openspec_pinned.py` (lines 186, 221-224, 304): run
  `guard.openspec_strict(root, scope, run=<the test's fake runner>, notes=notes)` with the same inputs. Expect its
  notes and `decision.text()` in `out`, and assert `decision.rule == guard.OPENSPEC_RULE` and `.refused` for the
  failing case.
- [ ] 6.9 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the delivered `delivered-wording` warning names no troupe test file;
  - a replay with a reworded `next_step` passes:
    `uv run --no-config --no-project --python 3.15 scripts/delivery_preview.py run --target troupe --target-dir <worktree>`,
    from an infrastructure checkout whose `next_step` is reworded locally and not committed.

## 7. website pull request (a worker of its own, after this change's apply)

Hand-over: in troupe-run/website, the same as group 6 (part of infrastructure#658):

- [ ] 7.1 `scripts/tests/test_openspec_pinned.py` (lines 184, 217-220, 305): as 6.8.
- [ ] 7.2 `scripts/tests/test_ci_scope.py` (lines 124, 163): call `ci_paths.decide(...)` with the test's fake `gh`, the
  same temporary repository and the same arguments `ci_scope` passes. Expect its `why` in `err`, and assert the
  case by `since_before` and `check-args`.
- [ ] 7.3 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the warning names no website test;
  - a replay with a reworded `ci_paths` reason passes.

## 8. claude-plugins pull request (a worker of its own, after this change's apply)

Hand-over: in troupe-run/claude-plugins, the same (part of infrastructure#658):

- [ ] 8.1 `scripts/tests/test_openspec_pinned.py` (lines 187, 220-223, 291): as 6.8.
- [ ] 8.2 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the warning names no claude-plugins test;
  - a replay with the OpenSpec note reworded passes.

## 9. Turning the rule to refusing (its own change, once groups 6-8 have merged)

- [ ] 9.1 In infrastructure, set `REFUSES = True` in `scripts/guard_wording.py` and remove `next_step`'s "Unchanged
  wording: troupe's tests pin it" comment. Make the rule's row in docs/development-workflow.md say it refuses, and
  update the "warns until the targets are clean" requirement. Verify:
  - the rule's tests for the refusal;
  - each target's `delivery preview` passes, which shows no target test copies delivered wording;
  - the pull request closes #658.
