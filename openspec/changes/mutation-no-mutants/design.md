# Design

## Context

See proposal.md for why. A pull request run passes `mutation_run.py` a `--only` map of mutmut name globs, one
`<module>.<function>__mutmut_*` per changed function (`mutation_pr.plan`). `run_mutmut` hands a unit's globs to
`mutmut run`. mutmut 3.8.1 generates every mutant in the unit, runs its stats pass, and only then filters by the globs
(`collect_source_file_mutation_data`, `mutmut/__main__.py:815`). When nothing matches, an uncaught `assert` ends it with
exit 1. `run_mutmut` treats every exit other than 0 and -1 as a failed run, except the "could not find any test case"
stop that `none_reached` recognises from the output's kept tail (#399).

troupe#677's job log shows mutmut's output for this case:

```
    assert filtered_mutants, f"Filtered for specific mutants, but nothing matches\n\nFilter: {mutant_names}"
           ^^^^^^^^^^^^^^^^
AssertionError: Filtered for specific mutants, but nothing matches

Filter: ('troupe_vcs_files.xǁFilesAdapterǁremote_url__mutmut_*',)
```

## Goals / Non-Goals

**Goals:**

- A unit whose changed functions have no mutants reports nothing and the run goes on (the spec delta).
- Every other mutmut failure still fails the run, as now.

**Non-Goals:**

- Naming such units in the pull request comment. The comment's mutant count covers it (D4).
- Knowing before `mutmut run` that a function has no mutants. mutmut 3.8.1 has no command that only generates
  mutants, and `mutation_pr` copying mutmut's mutation rules would drift from them.

## Decisions

**D1. Recognise mutmut's exact words, as `none_reached` does.** A new constant holds `Filtered for specific mutants,
but nothing matches`, with the same note as `UNREACHED` to check it again when `scripts/mutation.json` moves mutmut.
The match needs exit 1 and a line of the kept tail that, after the spinner's last carriage return and stripped, is
`AssertionError: ` followed by those words. It isn't enough for the words to appear somewhere: the traceback's source
line also contains them, inside the f-string, and that line would be there for any failure in that statement.
*Alternative:* catch any exit 1 whose tail mentions "nothing matches". Rejected because it's looser than it needs to be,
and the spec says the message is recognised exactly.

**D2. Only a run given names can end this way.** The check applies only when `names` is not empty. A scheduled run
passes no names, so mutmut never filters there. If the words ever came from a run with no names, it would still be a
failure, which is the safe direction.

**D3. Report no modules for the unit.** `run_mutmut` returns an empty map straight after the log line, before
rendering survivors or reading `mutants/`. `mutants/` holds every generated mutant of the unit, with no results, and
reading it would report modules nobody asked about. Returning inside the `try` keeps the `finally` cleanup (the
checkout's `src` link, the plugin files and the peaks summary).
*Alternative:* let `from_mutmut` read `mutants/` and filter. Rejected: it does work only to throw it away, and gets
nothing right that the empty map gets wrong.

**D4. The log line is the record. The report format doesn't change.** The run prints
`mutation_run: <unit>: no mutant matches the changed functions (<globs>); nothing to mutate there`. The comment already
reports `N mutants on changed code`, which is 0 when every unit ends this way. Naming the units in the comment would
need a new report field across the job boundary (the `run` job hands the comment job only a report, `REPORT_VERSION`).
That's more surface than this fix needs, and nothing in the issue asks for it.

## Risks / Trade-offs

- [A later mutmut changes the words, or raises something other than `AssertionError`] → the match fails, and the run
  fails as it does today, visibly. The constant's note says to check it again when the version moves, as `UNREACHED`'s
  does.
- [A unit with globs that match nothing because of a bug in `mutation_pr.plan` (a wrong module name)] → it would also
  read as nothing to mutate, where today it fails loudly. The log line prints the globs so the cause is visible, and
  `plan`'s naming is covered by its own tests. Accepted: telling the two apart needs mutmut's mutant list, which only
  `mutmut run` makes.

## Migration Plan

`scripts/mutation_run.py` is a delivered file. After this merges and CI applies it, the delivery commits it to both
`guard_targets`, troupe and website, and the plan shows one change to it per target. Nothing needs migrating. To roll
back, revert the commit, and the next delivery restores the old file. Once troupe has it, troupe#677 re-runs `mutate
the changes`.
