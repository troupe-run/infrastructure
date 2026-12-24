# Design

## Context

A delivery writes files straight to each target's `main`. The delivery preview runs each target's `scripts/check.py
--delivery` with the new files in place (docs/development-workflow.md, "The delivery preview"), so a target's test
that copies a delivered sentence fails the preview when the sentence is reworded here (#658, found on #656).

Survey of the three targets' `main` on 2026-12-24 (troupe 4e49268, website b326dbd, claude-plugins 3777513): an AST
scan of every string literal in their tests against the delivered files, then a read of each hit. It found 34
assertions on delivered wording (troupe 22, website 7, claude-plugins 5). It also found machine contracts (CLI flags,
`::error::`, `scope=`/`check-args=`, `issue-url=`, the capacity marker) and delivered files' structure (YAML keys,
manifest shape, the API). No target code parses delivered wording at run time.

| Source | Pinned in |
|---|---|
| `runner_capacity.py` `legs`, `next_step`, `result_problem` | troupe `test_capacity_legs`, `test_check_result`, `test_check_result_integration` |
| guard: `activate_hooks` notice | troupe `test_check_activation` |
| guard: `CheckPathsError` (malformed, wildcard) | troupe `test_check_scope` |
| guard: `tag_violations`, with `guard_pytest`'s `guard: ` report | troupe `test_guard_pytest_workers` |
| guard: `openspec_strict` (validated note, refusal, unreadable result) | all three `test_openspec_pinned` (15 sites) |
| `quality_gates.py` `_size_problem` | troupe `test_size_limits_integration` |
| `ci_paths.py` `decide` reasons | website `test_ci_scope` |

Machine contracts stay pinned: they're an API, and changing one is a breaking change whatever this change does.
Three of troupe's tests retype a delivered constant, though, and those switch to importing it (`CAPACITY` in
`test_capacity_legs`, `NO_RUNNER` in `test_check_result_integration`, `HOOKS_PATH` in `test_check_activation`).

## Goals / Non-Goals

**Goals:** this repository can reword any delivered sentence and change only its own tests. A target's test keeps
checking what the target owns. A new copy is flagged when it's written, not when a reword trips over it.

**Non-goals:**
- Freezing machine contracts.
- Comparing TypeScript tests or workflow YAML. Their delivered-text matches are all commands, keys and expressions.
- claude-plugins' `test_catalogue`, which holds the delivered skills to its description length limits. That's a
  real limit, not wording.

## Decisions

### D1. Targets build the text from the delivered file (option A)

Options considered, decided 2026-12-24 (option A, relayed by the orchestrator):

- **A.** Import the wording. The target calls an exported constant or function with its own values.
- **B.** Assert only the values. The target checks `"#608" in out` and the requeue command. A reword that drops a
  value still fails the target, and the test no longer shows which case was hit.
- **C.** Move the wording tests here. The target keeps only exit codes and calls, so it checks the least end to end.

With A, troupe's capacity test expects `leg_line(name, next_step(Leg(..., attempt=1, ...), now))`:
- If the wording changes here, the test still passes.
- If troupe's `ci.yml` passes the wrong attempt or event, the line differs and the test fails. That's troupe's own
  wiring, and still checked.

### D2. Export only what a target can't already compute

A target builds the expected value one of two ways:
1. By calling a public function with the test's own inputs. `CheckPathsError` comes from `check_paths(text)`, the
   tag violations from `tag_violations(TestReads(...), check_paths(text))`, the OpenSpec note and decision from
   `openspec_strict(root, scope, run=<the test's runner>, notes=...)`, and the `ci_paths` reason from `decide(...)`
   with the test's fake `gh`.
2. Through a new export, where the sentence is built inside the function under test, or is private:

| Export | Now | Used by |
|---|---|---|
| `runner_capacity.leg_line(name: str, then: str) -> str`: the escaped `::error::` line, with no newline | inline in `legs` | troupe `test_capacity_legs` |
| `guard.hooks_activated(configured: str \| None) -> str`, in `guard.py` beside `activate_hooks` | inline in `activate_hooks` | troupe `test_check_activation` |
| `quality_gates.size_problem(path, before, size, limit, declared) -> str` | private `_size_problem` | troupe `test_size_limits_integration` |
| `guard_pytest.report_text(found: Sequence[str]) -> str`: the teardown report | inline in the hook | troupe `test_guard_pytest_workers` |

Each delivered function that now uses its export behaves exactly as before: this pull request changes no output.
Tests here pin each export's wording, and a test of the caller checks it prints the export's result.

`next_step` keeps its "Unchanged wording: troupe's tests pin it" comment until troupe's tests are migrated: task 9
removes it.

### D3. What the rule compares

- **A test file** is a `.py` file not listed in `.github/guard-delivery.json`, with a `tests` directory in its path,
  or named `test_*.py`, `*_test.py` or `conftest.py`.
- **Strings** are every string constant in the module's AST, the fixed parts of f-strings included. Module, class and
  function docstrings don't count. A string's words are its whitespace-separated tokens.
- **A copy** is a run of at least 4 consecutive words in a test string that also appears, consecutively, in a string
  of a delivered `.py` file. Comparing runs rather than whole strings catches f-strings split at different places:
  - troupe's `f"...auto-merge re-queues #608; if it says it didn't, re-queue with {command}"`;
  - against the source's `f"...auto-merge re-queues #{number}; if it says it "`.

  The shared run is "the merge queue drops this entry, and auto-merge re-queues".
- **The target's own words are excluded.** A run that also appears in a string of the target's own non-test,
  non-delivered `.py` files is the target's own text. For example, troupe's `check.py` and `quality_gates.py` both
  say "fix it there, never by hand".
- **Four words, at the decided threshold.** It misses "only openspec/ changed" (3 words) and "rebased", so the docs
  carry the rule for those. Task 3.3 measures it on the three targets' `main` before it ships.

### D4. What the flag names

- Each copied run is mapped to the delivered string's enclosing top-level definition: a function, a class (named as
  `Class.method` for a method) or a module-level assignment. The module is the file's stem, since every target
  imports delivered scripts by stem from `scripts/`.
- The message, in the owner's wording rule (what was copied, from where, and the exact import to use):

```
guard: delivered-wording (warning): scripts/tests/unit/test_capacity_legs.py:137 copies "the merge queue drops this
  entry, and auto-merge re-queues" from scripts/runner_capacity.py (next_step), so rewording it in
  troupe-run/infrastructure fails this test.
  fix: build the expected text from the delivered script: `from runner_capacity import next_step`, called with this
  test's values (docs/development-workflow.md, "Testing a delivered script in a target").
```

- When the enclosing name is private (it starts with `_`), the fix says so. It points to the public function that
  returns the text, called with the test's inputs, or asks for an export in troupe-run/infrastructure.
- One flag per test string, naming the longest run.

### D5. Where it runs

- **The commit hook** runs it on the staged test files, read from the index, beside `delivered-file`. The delivered
  list and files are read from the index too.
- **The `guard` check** (`run_ci` in `guard_range.py`) runs it on the range's changed test files at the head.
- **This repository** has no `.github/guard-delivery.json`, so the rule doesn't apply here. It also doesn't apply to
  a commit that stages no test file. Parsing the ~25 delivered files then costs well under a second; task 3.3
  measures it.

### D6. Warn first, as one constant

- `REFUSES = False` in `guard_wording.py`. While it's False:
  - the commit hook prints the flags to stderr and allows the commit;
  - the `guard` check prints each one as a GitHub `::warning::` line and passes.
- Task 9 sets `REFUSES = True`, so each flag becomes a `delivered-wording` refusal. It's a change to a delivered file,
  so it goes through a plan and a delivery like this one.

### D7. A module of its own

`scripts/guard_wording.py` holds the rule, so guard.py and guard_range.py stay one review's read. It's in
`GUARD_MODULES` (`guard_facts.py`) and `guard_files` (`tofu/guard_delivery.tf`), which a test checks agree.

## Risks / Trade-offs

- **False positives.** A common 4-word phrase in both a test and a delivered script gets flagged. The own-code
  exclusion and the docstring exclusion cut most of them, and warn mode shows the rest before anything refuses.
  Task 3.3 lists every flag on the three targets' `main`. Any that isn't a real copy is fixed in the matcher before
  the pull request is marked ready.
- **Tautology.** A target expecting `next_step(...)` doesn't check next_step's sentence. That's intended: the
  sentence is tested here. The target still checks the inputs it passes, and which case it's in.
- **The exports are an API.** Renaming `leg_line` or changing its arguments still fails a target. That's a visible,
  deliberate change, unlike a reword.

## Migration Plan

1. **This pull request:** the exports, the rule in warn mode, and the docs. No output changes, so each target's
   preview passes with its tests as they stand. The plan shows, for each of troupe, website and claude-plugins: one
   new file (`scripts/guard_wording.py`), and changed `scripts/guard.py`, `scripts/guard_facts.py`,
   `scripts/guard_range.py`, `scripts/guard_pytest.py`, `scripts/runner_capacity.py`, `scripts/quality_gates.py` and
   `.github/guard-delivery.json`.
2. **After the apply,** three pull requests, one per target, each its own worker and worktree (tasks 6, 7 and 8).
   Each one's warn-mode flags should go to none.
3. **Then the last change** sets `REFUSES = True` and removes `next_step`'s comment (task 9). It closes #658.

Rollback: before step 3, nothing refuses. After it, setting `REFUSES` back to False is one delivery.

## Open Questions

None. The 4-word threshold and the warn-first order were decided 2026-12-24. Comparing word runs, rather than whole
strings, is D3's reading of "a string literal of at least 4 words that appears verbatim": it catches split f-strings.
If task 3.3 shows it's too broad, I'll raise it before the pull request is marked ready.
