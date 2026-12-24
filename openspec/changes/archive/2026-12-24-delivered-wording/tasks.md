# Tasks

## 1. The exports (design D2)

- [x] 1.1 `scripts/runner_capacity.py`: add `leg_line(name: str, then: str) -> str`, the escaped
  `::error::{name}: {CAPACITY}; {then}` line, and make `legs` print with it. Verify in
  `scripts/tests/test_runner_capacity.py`:
  - `leg_line` pins today's wording for a pull request's attempt 1 and for a merge group's #608;
  - `legs`' output for both is `leg_line(...)` of `next_step(...)`, unchanged from today's text.

  Done: `uv run pytest scripts/tests/test_runner_capacity.py` passed 76 tests on 2026-12-24, the existing `legs`
  tests among them, unchanged.
- [x] 1.2 `scripts/guard_facts.py`, re-exported by `scripts/guard.py`: add `hooks_activated(configured: str | None) ->
  str`, which `activate_hooks` uses. It sits beside `HOOKS_PATH`, since guard.py is near the size limit (#669). Verify
  in the guard's activation tests:
  - its wording for an unset and for a different `core.hooksPath`;
  - `activate_hooks`' notice is unchanged.

  Done: `uv run pytest scripts/tests/test_guard_session.py scripts/tests/test_check_activation.py` passed 21 tests on
  2026-12-24.
- [x] 1.3 `scripts/quality_gates.py`: rename `_size_problem` to `size_problem`, unchanged. Verify that the size tests
  pass, and that one asserts `size_result`'s problem equals `size_problem(...)`.

  Done: `uv run pytest scripts/tests/test_guard_quality_gates.py -k size` passed 16 tests on 2026-12-24.
- [x] 1.4 `scripts/guard_pytest.py`: add `report_text(found: Sequence[str]) -> str`, the `guard: `-prefixed lines the
  teardown report holds, and use it. Verify that its test pins the text and that the plugin's report equals it.

  Done: `uv run pytest scripts/tests/test_guard_pytest.py` passed 39 tests on 2026-12-24.

## 2. The rule (design D3, D4, D6, D7)

- [x] 2.1 Write `scripts/guard_wording.py`, standard library only:
  - the test-file test;
  - string extraction, without docstrings and with f-string parts;
  - the shared runs: found 4 words at a time, flagged at 5 or more (design D3);
  - the own-code exclusion;
  - the enclosing name;
  - `WORDING_REFUSES = False`;
  - a function from (test paths, reader, delivered list, own sources) to a list of flags, each with its `Decision`
    text.

  Verify in a new `scripts/tests/test_guard_wording.py`:
  - troupe's merge-group assertion is flagged with `next_step` and the shared run;
  - the same expectation built with `leg_line(..., next_step(...))` isn't;
  - a docstring quoting a delivered sentence isn't;
  - a 4-word copy isn't, and a 5-word one is;
  - a 5-word run whose 4-word parts the target's own code holds isn't;
  - a run the target's own `check.py` also holds isn't;
  - a copy of a module-level constant names the constant;
  - a copy from a method names `Class.method`;
  - a copy from a private function says it's private, and names the way to a public one;
  - a delivered file isn't judged as a test;
  - a repository with no delivered list gets no flag;
  - a file that doesn't parse is skipped, with a note.

  Done: `uv run pytest scripts/tests/test_guard_wording.py` passed 19 tests on 2026-12-24.
- [x] 2.2 Add the module to `GUARD_MODULES` in `scripts/guard_facts.py` and to `guard_files` in
  `tofu/guard_delivery.tf`. Verify that the test that checks the two agree passes.

  Done: it's also in `tofu/probe/main.tf` and `scripts/guard_tests_needed.py`, and guard.py re-exports the module's
  public names and `DELIVERED_WORDING_RULE`. `uv run pytest scripts/tests/test_guard_modules.py` passed 7 tests on
  2026-12-24.

## 3. Running it (design D5)

- [x] 3.1 The commit hook (`run_pre_commit`): flag the staged test files, reading the index, and print each warning to
  stderr while the commit goes ahead. Verify with a hook test in a temporary receiving repository:
  - a staged copying test commits and prints the warning;
  - a commit with no test file reads no delivered file.

  Done: `scripts/tests/test_guard_wording_hooks.py`. With 3.2's tests,
  `uv run pytest scripts/tests/test_guard_wording_hooks.py` passed 6 tests on 2026-12-24. A test that builds its text gets no warning.
- [x] 3.2 The `guard` check (`run_ci`): flag the range's changed test files at the head, as `::warning::` lines, and
  pass. Verify with a range test, plus one that a refusing `WORDING_REFUSES` (patched) fails the check under
  `delivered-wording`.

  Done: the same file. It checks the warning is one `::warning::` line, that a patched `WORDING_REFUSES` fails
  `run_ci` under `delivered-wording`, and that the source repository gets no warning.
- [x] 3.3 Measure it on the three targets' `main`, with each target's own test files and delivered list. Record:
  - every flag, and whether each is one of the survey's pins (design, Context) or a false positive;
  - the time on the largest target.

  Expected: the survey's pins are flagged, with no false positives, in well under a second. Fix the matcher for any
  false positive, or bring it to the orchestrator if it can't be told apart.

  Done 2026-12-24, with `/tmp/w658tools/measure.py` (not kept: it runs `wording_copies` over each target's
  `git ls-files`).
  - At 4 words there were 21 flags, 5 of them false positives. Excluding the targets' raw own text hid real pins.
  - Brought to the orchestrator, who chose 5 words.
  - At 5 words: 9 flags, no false positives. The two real pins it misses are named in 6.3 and 6.5.
  - Time: 3.5 s for all of troupe's 770 test files, and 1.3 s for one, at load ~60. That's not "well under a second"
    on this machine, but only a commit or range that changes a test file pays it. Recorded in design D3.

## 4. The docs

- [x] 4.1 The docs:
  - **`docs/delivery-preview.md`, new.** "The delivery preview" moves here from `docs/development-workflow.md`, which
    keeps a pointer under the same heading. `development-workflow.md` is at its size ceiling, and the owner's
    direction is to split rather than raise one, so the ceiling in `quality-gates.toml` is lowered to the page's new
    size, rounded up to the next KiB.
  - **A section, "Testing a delivered script in a target".** Test the wiring and the case, build delivered text from a
    constant or a function called with the test's values, never copy it, and the exact wording is tested here.
  - **The `delivered-wording` row** in the rule table, saying it warns.
  - **A line in "When it fails"**, pointing to the new section.

  Verify that `uv run scripts/check.py`'s docs and size checks pass.

  Done: the full check passed in this commit's hook on 2026-12-24, its size gate and `test_guard_docs.py` included.

## 5. This pull request

- [x] 5.1 The full check passes, with the slot (`#658 slot: request`). Done: the commit hook's full check of
  908420ec passed (tests in 236 s, size gate passed), in the slot COORDINATOR gave.
- [x] 5.2 A draft pull request that closes #671 and is "part of #658" (no closing word before 658). Its body names the
  expected plan: for each of troupe, website and claude-plugins, one new file (`scripts/guard_wording.py`) and changes to:
  - `scripts/guard.py`, `scripts/guard_facts.py`, `scripts/guard_range.py`, `scripts/guard_pytest.py`;
  - `scripts/runner_capacity.py`, `scripts/quality_gates.py`;
  - `.github/guard-delivery.json`.

  Every `delivery preview (<target>)` passes. Done: #673; `delivery_preview.py changed` lists exactly those 8 files
  for each target, and local replays of 908420ec passed (troupe 1448 passed, 2 Windows-only skipped; website 104;
  claude-plugins 178).
- [x] 5.3 The review is clean and the archive is amended into the last commit. Done: the review of 908420ec found
  nothing; the later reviews' three findings (a README row, a test that couldn't fail, a docstring) were fixed
  in this commit and their conversations resolved; this archive is amended into it.
- Follow-up, after the archive push: mark it ready, and check that CI's delivery previews pass and the posted plan
  matches 5.2.

Groups 6-9 are hand-overs, not this change's tasks: each is its own pull request, tracked by the issue in its
heading (each a sub-issue of #658), whose body carries the group. They are listed here as the record of what was
handed over.

## 6. troupe pull request (a worker of its own, after this change's apply): troupe-run/troupe#940

Hand-over: in troupe-run/troupe, make troupe's tests build delivered wording from the delivered scripts
(infrastructure#658; docs/delivery-preview.md, "Testing a delivered script in a target"). It's part of #658, not
its close. Change only tests, and check meaning, not sentences:

- 6.1 `scripts/tests/unit/test_capacity_legs.py`:
  - drop the retyped `CAPACITY` literal (line 28);
  - expect `runner_capacity.leg_line("check (macos-latest, Python 3.14)", runner_capacity.next_step(runner_capacity.Leg(REPOSITORY, RUN_ID, 1, event, head_branch), now))`
    plus `"\n"`, for the pull request case and the merge group case;
  - keep the `rerun` POST and the `pr comment 608` assertions.
- 6.2 `scripts/tests/unit/test_check_result.py` (lines 47, 49, 60, 70, 71, 78): expect
  `runner_capacity.result_problem("the legs'", result)` in the reason, in place of the typed sentences and the
  negative `"known to report" not in` pin.
- 6.3 `scripts/tests/integration/test_check_result_integration.py` (lines 40-41). This is one of the two real pins
  the 5-word rule doesn't flag (design D3), so fix it by name:
  - the start is `"check: failed, "` (troupe's own) followed by `result_problem("the legs'", "abandoned")`;
  - `runner_capacity.NO_RUNNER` replaces the typed `"no runner (GitHub capacity)"`.
- 6.4 `scripts/tests/integration/test_check_activation.py` (lines 22-24, 31): `guard.HOOKS_PATH` for `".githooks"`,
  and `guard.hooks_activated(<the value before>)` in the notice.
- 6.5 `scripts/tests/integration/test_size_limits_integration.py` (lines 48-51): expect
  `[quality_gates.size_problem("contributing/releasing.md", BEFORE, AFTER, 49152, False)]`. This is the other real pin
  the 5-word rule doesn't flag (its "above the limit of" is 4 words; design D3), so fix it by name.
- 6.6 `scripts/tests/unit/test_check_scope.py` (lines 105-106): expect the text of the `CheckPathsError` that
  `guard.check_paths(<the same bad declaration>)` raises (`.decision().text()`), in the message.
- 6.7 `scripts/tests/integration/test_guard_pytest_workers.py` (lines 80-84, 191-194): build each expected line
  with `guard_pytest.report_text(guard.tag_violations(guard.TestReads(<nodeid>, <tags>, <reads>), guard.check_paths(<the declaration>)))`.
  Match the report lines exactly, not by fnmatch on the sentence.
- 6.8 `scripts/tests/unit/test_openspec_pinned.py` (lines 186, 221-224, 304): run
  `guard.openspec_strict(root, scope, run=<the test's fake runner>, notes=notes)` with the same inputs. Expect its
  notes and `decision.text()` in `out`, and assert `decision.rule == guard.OPENSPEC_RULE` and `.refused` for the
  failing case.
- 6.9 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the delivered `delivered-wording` warning names no troupe test file;
  - a replay with a reworded `next_step` passes:
    `uv run --no-config --no-project --python 3.15 scripts/delivery_preview.py run --target troupe --target-dir <worktree>`,
    from an infrastructure checkout whose `next_step` is reworded locally and not committed.

## 7. website pull request (a worker of its own, after this change's apply): troupe-run/website#260

Hand-over: in troupe-run/website, the same as group 6 (part of infrastructure#658):

- 7.1 `scripts/tests/test_openspec_pinned.py` (lines 184, 217-220, 305): as 6.8.
- 7.2 `scripts/tests/test_ci_scope.py` (lines 124, 163): call `ci_paths.decide(...)` with the test's fake `gh`, the
  same temporary repository and the same arguments `ci_scope` passes. Expect its `why` in `err`, and assert the
  case by `since_before` and `check-args`.
- 7.3 `scripts/tests/test_check.py` (lines 340, 368, 403): the rule flags its stand-in guard's notice, which copies
  "Activated the repository's git hooks". A stand-in needn't sound like the guard, so give it website's own words,
  or build its notice and the expectation from `guard.hooks_activated(...)`.
- 7.4 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the warning names no website test;
  - a replay with a reworded `ci_paths` reason passes.

## 8. claude-plugins pull request (a worker of its own, after this change's apply): troupe-run/claude-plugins#24

Hand-over: in troupe-run/claude-plugins, the same (part of infrastructure#658):

- 8.1 `scripts/tests/test_openspec_pinned.py` (lines 187, 220-223, 291): as 6.8.
- 8.2 Verify:
  - `uv run scripts/check.py --delivery` passes;
  - the warning names no claude-plugins test;
  - a replay with the OpenSpec note reworded passes.

## 9. Turning the rule to refusing (its own change, once groups 6-8 have merged): #672

- 9.1 Measure the rule again on all three targets' `main`, as 3.3 did, and put the result in the pull request:
  every flag, and whether each is a real copy or a false positive. Expected: none of either. A false positive found
  here goes to the orchestrator before anything refuses.
- 9.2 In infrastructure, set `WORDING_REFUSES = True` in `scripts/guard_wording.py` and remove `next_step`'s
  "Unchanged wording: troupe's tests pin it" comment. Make the rule's row in docs/development-workflow.md say it
  refuses, and update the "warns until the targets are clean" requirement. Verify:
  - the rule's tests for the refusal;
  - each target's `delivery preview` passes, which shows no target test copies delivered wording;
  - the pull request closes #658.
