# Tasks

## 1. Confirm mutmut's behaviour

- [ ] 1.1 Run real mutmut 3.8.1 (`uvx --from mutmut==3.8.1`, in a scratch project outside the repository) with a glob
      for a function whose body is `return None`. It exits 1, and its output has the line `AssertionError: Filtered for
      specific mutants, but nothing matches`. Record the command and what it printed here.

## 2. Recognise the stop

- [ ] 2.1 Tests first, in a new `scripts/tests/test_mutation_no_mutants.py` (mutmut faked as in
      `test_mutation_unreached.py`). They fail on main before 2.2:
      - with names for unit a, exit 1 and the `AssertionError:` line: no modules for a, unit b is still mutated and
        reported, and the log names a, the reason and its globs;
      - exit 1 with only the traceback's source line (the words inside the f-string), with other words, or with the
        words and exit 2: `RunError` naming the unit;
      - the words from a run given no names: `RunError` (D2);
      - the checkout's `src` link and the plugin files are removed after the stop.
- [ ] 2.2 `run_mutmut` recognises the stop (D1, D2) with the words in one constant beside `UNREACHED`, logs it and
      returns no modules (D3, D4). Verify with `uv run pytest scripts/tests/test_mutation_no_mutants.py
      scripts/tests/test_mutation_unreached.py scripts/tests/test_mutation_run.py`.
- [ ] 2.3 Through `mutation_pr.main`: a run in which one unit stops this way and another is mutated writes the
      report, with that unit's mutants, and exits 0. Test in `test_mutation_pr.py`.

## 3. Docs and check

- [ ] 3.1 `docs/development-workflow.md`, "mutmut's limits here": a pull request's unit whose changed functions have
      no mutants is logged and reported as nothing to mutate. `mutation_locator_check.py`'s docstring names the new
      constant beside `UNREACHED` as words to check again on a mutmut upgrade. Verify that the docs checks in
      `uv run scripts/check.py` pass.
- [ ] 3.2 `uv run scripts/check.py` passes in full, and `openspec validate mutation-no-mutants --strict` passes.

## Workflow follow-up

- The plan shows one change to `scripts/mutation_run.py` for each of `guard_targets`, troupe and website.
- After the merge and apply, confirm that the delivery reaches troupe's `main`, then tell the orchestrator so
  troupe#677 can re-run `mutate the changes`.
