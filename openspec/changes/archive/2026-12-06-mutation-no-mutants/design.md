# Design

## Context

See proposal.md for why. A pull request run passes `mutation_run.py` a `--only` map of mutmut name globs, one
`<module>.<function>__mutmut_*` per changed function (`mutation_pr.plan`). `run_mutmut` hands a unit's globs to
`mutmut run`. In mutmut 3.8.1, `_run`:

1. generates every mutant of the unit, writing each source file's mutant names as the keys of `exit_code_by_key` in
   `mutants/<path>.meta`;
2. runs its stats pass, which writes `mutants/mutmut-stats.json` (`save_stats()`) only once the pass has succeeded.
   Every `exit(1)` in the pass comes before it;
3. filters the generated names by the globs (`collect_source_file_mutation_data`, `mutmut/__main__.py:815`), where an
   uncaught `assert` ends it with exit 1 when nothing matches. A match is `key in names or fnmatch.fnmatch(key, name)`;
4. then runs the clean tests and the mutants.

`run_mutmut` clears `mutants/` before a pull request run, so neither file is left from an earlier run. It treats every
exit other than 0 and -1 as a failed run, except the "could not find any test case" stop that `none_reached`
recognises from the output's kept tail (#399).

Task 1.1 ran real mutmut 3.8.1 with a glob for a function whose body is `return None`. It exited 1, printing
`AssertionError: Filtered for specific mutants, but nothing matches`, as troupe#677's job log did. Its `mutants/` held
`mutmut-stats.json` and a `.meta` naming only the other function's mutants.

## Goals / Non-Goals

**Goals:**

- A unit whose changed functions have no mutants reports nothing, and the run goes on (the spec delta).
- Every other mutmut failure still fails the run, as now.
- A mutmut upgrade that rewords its message doesn't bring the failure back.

**Non-Goals:**

- Naming such units in the pull request comment. The comment's mutant count covers it (D5).

## Decisions

**D1. Recognise the case from mutmut's files, not its words.** After `mutmut run` exits 1 for a unit given names,
`run_mutmut` checks two things. mutmut's stats file exists in `mutants/`, so the stats pass completed. And no name in
any `mutants/**/*.py.meta`'s `exit_code_by_key` matches a glob, by mutmut's own rule (step 3, copied, not
approximated). When both hold, the unit has nothing to mutate. In 3.8.1, the filter's assert is the only exit 1 past
the stats pass when nothing matches: the clean tests and everything after them come later.
*Alternative (the first draft):* match the `AssertionError: Filtered for specific mutants, but nothing matches` line
in the kept tail, as `none_reached` does. Rejected after review. A mutmut upgrade that rewords the assertion would
silently bring back the lost report. The files are already the run's contract with mutmut: the report (`from_mutmut`)
and the kept state (`mutation_state`) read the same `.meta` keys, and the locator check is re-run on every upgrade.
*Alternative:* find out before `mutmut run`. Not available: mutmut 3.8.1 has no command that only generates mutants.
Calling its `mutate_file_contents` ourselves (as `mutation_locator_check.py` does) would rebuild its module naming
from the outside, and would cost a second generation pass.

**D2. Only a run given names, and only exit 1.** A scheduled run passes no names, so mutmut never filters, and the
check never applies there. Any other exit code, or a run with no stats file (a failure in generation or in the stats
pass), fails as now. The "could not find any test case" stop (#399) exits in the stats pass, before the stats file is
saved, so it's never read as nothing to mutate.

**D3. Unreadable files fail loudly.** A `.meta` that isn't JSON, has no `exit_code_by_key` object, or whose keys
aren't strings raises `RunError` naming the file. It is never read as "no names". That's malformed input, and reading
it as absent would turn a broken run into an empty one.

**D4. Report no modules for the unit.** `run_mutmut` returns an empty map straight after the log line, before
rendering survivors. `mutants/` holds the unit's other mutants, with no results, and reading it would report modules
nobody asked about. Returning inside the `try` keeps the `finally` cleanup (the checkout's `src` link, the plugin
files and the peaks summary).

**D5. The log line is the record. The report format doesn't change.** The run prints
`mutation_run: <unit>: no mutant mutmut generated matches the changed functions (<globs>); nothing to mutate there`.
The comment already reports `N mutants on changed code`, which is 0 when every unit ends this way. Naming the units in
the comment would need a new report field across the job boundary (`REPORT_VERSION`), and nothing asks for it.

## Risks / Trade-offs

- [A later mutmut writes its stats file elsewhere, renames `exit_code_by_key`, or moves the filter before the stats
  pass] → the check finds no stats file (the run fails as today, visibly), or raises on the `.meta` (D3). The report's
  own reading of `.meta` would break in the same upgrade. `mutation_locator_check.py`'s docstring lists these facts
  among those to check again when `scripts/mutation.json` moves mutmut.
- [A later mutmut adds an exit 1 after the stats pass that happens even when nothing matches] → that failure would
  read as nothing to mutate for the unit. Only a unit with no matching mutants is affected, and there would have been
  nothing to report for it anyway. The upgrade check covers it.
- [Globs that match nothing because of a bug in `mutation_pr.plan` (a wrong module name)] → that would also read as
  nothing to mutate, where today it fails. The log line prints the globs so the cause is visible, and `plan`'s naming
  has its own tests.

## Migration Plan

`scripts/mutation_run.py` is a delivered file. After this merges and CI applies it, the delivery commits it to both
`guard_targets`, troupe and website, and the plan shows one change to it per target. Nothing needs migrating. To roll
back, revert the commit, and the next delivery restores the old file. Once troupe has it, troupe#677 re-runs `mutate
the changes`.
