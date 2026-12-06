# Tasks

## 1. Confirm mutmut's behaviour

- [x] 1.1 Run real mutmut 3.8.1 (`uvx --from mutmut==3.8.1`, in a scratch project outside the repository) with a glob
      for a function whose body is `return None`. It exits 1, and its output has the line `AssertionError: Filtered for
      specific mutants, but nothing matches`. Record the command and what it printed here.
      Done 2026-12-06: `uvx --python 3.13 --from mutmut==3.8.1 --with pytest mutmut run 'pkg.x_nothing__mutmut_*'`
      over `src/pkg/__init__.py` (`nothing()` returning None, `inc(a)` returning `a + 1`). It exited 1, ending with
      `AssertionError: Filtered for specific mutants, but nothing matches` and `Filter: ('pkg.x_nothing__mutmut_*',)`.
      `mutants/` held `mutmut-stats.json`, and `src/pkg/__init__.py.meta`, whose `exit_code_by_key` named only
      `pkg.x_inc__mutmut_1` and `_2`. In mutmut's source, `save_stats()` runs only after the stats pass succeeds (D1).

## 2. Recognise the stop

- [x] 2.1 Tests first, in a new `scripts/tests/test_mutation_no_mutants.py` (mutmut faked as in
      `test_mutation_unreached.py`). They fail on main before 2.2:
      - with names for unit a, exit 1, a stats file and `.meta` names that none of its globs match: no modules for a,
        unit b is still mutated and reported, and the log names a, the reason and its globs. It holds whatever mutmut
        printed, including other words than 3.8.1's;
      - matching uses mutmut's rule: an exact name, or an `fnmatch` glob (a class method's `ǁ` name too);
      - exit 1 with no stats file, exit 1 with a generated name matching a glob, exit 2 or another code, and a run given
        no names: `RunError` naming the unit (D2);
      - a `.meta` that isn't JSON, lacks `exit_code_by_key`, or holds it as anything but an object: `RunError` naming the file (D3);
      - the checkout's `src` link and the plugin files are removed after the stop.
- [x] 2.2 `run_mutmut` recognises the stop from mutmut's files (D1, D2, D3), logs it and returns no modules (D4, D5).
      Verify with `uv run pytest scripts/tests/test_mutation_no_mutants.py scripts/tests/test_mutation_unreached.py
      scripts/tests/test_mutation_run.py`.
- [x] 2.3 Through `mutation_pr.main`: a run in which one unit stops this way and another is mutated writes the
      report, with that unit's mutants, and exits 0. Test in `test_mutation_pr.py`.

## 3. Docs and check

- [x] 3.1 `docs/development-workflow.md`, "mutmut's limits here": a pull request's unit whose changed functions have
      no mutants is logged and reported as nothing to mutate. `mutation_locator_check.py`'s docstring adds the facts D1
      relies on (the stats file is saved only after a successful stats pass, before the filter) to what's checked
      again on a mutmut upgrade. Verify that the docs checks in `uv run scripts/check.py` pass.
- [x] 3.2 `uv run scripts/check.py` passes in full, and `openspec validate mutation-no-mutants --strict` passes.

## Workflow follow-up

- The plan shows one change to `scripts/mutation_run.py` for each of `guard_targets`, troupe and website.
- After the merge and apply, confirm that the delivery reaches troupe's `main`, then tell the orchestrator so
  troupe#677 can re-run `mutate the changes`.
