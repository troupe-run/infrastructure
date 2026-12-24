# Design

## Context

A delivery writes files straight to each target's `main`. The delivery preview runs each target's `scripts/check.py
--delivery` with the new files in place (docs/delivery-preview.md), so a target's test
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
| `guard.hooks_activated(configured: str \| None) -> str`, in `guard_facts.py` beside `HOOKS_PATH` (guard.py is near the size limit, #669) | inline in `activate_hooks` | troupe `test_check_activation` |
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
- **A copy** is a run of at least 5 consecutive words in a test string that also appears, consecutively, in a string
  of a delivered `.py` file. Runs are found 4 words at a time. Comparing runs rather than whole strings catches
  f-strings split at different places:
  - troupe's `f"...auto-merge re-queues #608; if it says it didn't, re-queue with {command}"`;
  - against the source's `f"...auto-merge re-queues #{number}; if it says it "`.

  The shared run is "merge queue drops this entry, and auto-merge re-queues". `::error::the` is one word.
- **The target's own words are excluded.** A 4-word run that also appears in a string of the target's own non-test,
  non-delivered `.py` files is the target's own text, and a copy is what's left. For example, troupe's `check.py`
  and `quality_gates.py` both say "fix it there, never by hand". So "it must be a number" in a troupe test isn't a
  copy, because troupe's own code says "must be a number". Its own files' raw text (YAML, comments) isn't used:
  troupe and website quote the activation notice and the OpenSpec note in comments, so that would hide real pins.
- **5 words, from task 3.3's measurement** (decided 2026-12-24, relayed by the orchestrator; it replaces the 4 first
  agreed). On the three targets' `main` (troupe 4e49268, website b326dbd, claude-plugins 3777513):
  - **At 4 words, 21 flags.** 11 were real pins, and 3 were website's `test_check.py` stand-in copying the
    activation notice. 5 were false positives, common phrases in a target's own test text:
    - "there's no pull request" (troupe `test_scripted_wait_for.py:32`);
    - "its own, as a" (`test_stop_tree.py:22`);
    - "never got a runner" (`test_ci_workflow.py:209`);
    - "the pull request's head" (`test_ci_workflow.py:529`);
    - "Fix: add it, declaring" (claude-plugins `test_catalogue.py:136`).
  - **At 5 words, 9 flags and no false positives.** They cover troupe's `test_check_activation`,
    `test_capacity_legs`, `test_check_result`, `test_check_scope` and `test_openspec_pinned`, website's `test_check`
    and `test_openspec_pinned`, and claude-plugins' `test_openspec_pinned`.
  - **What 5 misses.** Two real pins, both 4 words, in files nothing else flags. Task 6 fixes them by name:
    - "no runner (GitHub capacity)", a retyped `NO_RUNNER` (troupe `test_check_result_integration.py:41`);
    - "above the limit of", `size_problem`'s wording (troupe `test_size_limits_integration.py:49`).

    It also misses shorter copies, such as "only openspec/ changed" and "rebased", so the docs carry the rule for
    those.
  - Time: 3.5 s for all of troupe's 770 test files at load ~60, and 1.3 s for one staged troupe test.

### D4. What the flag names

- Each copied run is mapped to the delivered string's enclosing top-level definition: a function, a class (named as
  `Class.method` for a method) or a module-level assignment. The module is the file's stem, since every target
  imports delivered scripts by stem from `scripts/`.
- The message, in the owner's wording rule (what was copied, from where, and the exact import to use):

```
guard: delivered-wording (warning): scripts/tests/unit/test_capacity_legs.py:138 copies "the merge queue drops this
  entry, and auto-merge re-queues" from scripts/runner_capacity.py (next_step), so rewording it in
  troupe-run/infrastructure fails this test.
  fix: Build the expected text from the delivered script: `from runner_capacity import next_step`, called with this
  test's values (docs/delivery-preview.md, "Testing a delivered script in a target").
```

- When the enclosing name is private (it starts with `_`), the fix says so. It points to the public function that
  returns the text, called with the test's inputs, or asks for an export in troupe-run/infrastructure.
- One flag per test string, naming the longest run.

### D5. Where it runs

- **The commit hook** runs it on the staged test files, read from the index, beside `delivered-file`. The delivered
  list and files are read from the index too.
- **The `guard` check** (`run_ci` in `guard_range.py`) runs it on the range's changed test files at the head.
- **This repository** has no `.github/guard-delivery.json`, so the rule doesn't apply here. It also doesn't apply to
  a commit that stages no test file. The repository's own `.py` files are read only once a test string matches a
  delivered one (D3 measures the cost).

### D6. Warn first, as one constant

- `WORDING_REFUSES = False` in `guard_wording.py`. While it's False:
  - the commit hook prints the flags to stderr and allows the commit;
  - the `guard` check prints each one as a GitHub `::warning::` line and passes.
- Task 9 sets `WORDING_REFUSES = True`, so each flag becomes a `delivered-wording` refusal. It's a change to a delivered file,
  so it goes through a plan and a delivery like this one.

### D7. A module of its own

`scripts/guard_wording.py` holds the rule, so guard.py and guard_range.py stay one review's read. It's in
`GUARD_MODULES` (`guard_facts.py`) and `guard_files` (`tofu/guard_delivery.tf`), which a test checks agree.

## Risks / Trade-offs

- **False positives.** A common 5-word phrase in both a test and a delivered script gets flagged. There were none on
  today's `main` (D3), and warn mode shows any new one before anything refuses. Task 9 measures again before it
  turns refusing on.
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
3. **Then the last change** sets `WORDING_REFUSES = True` and removes `next_step`'s comment (task 9). It closes #658.

Rollback: before step 3, nothing refuses. After it, setting `WORDING_REFUSES` back to False is one delivery.

## Open Questions

None. The warn-first order, and then the 5-word threshold after task 3.3's measurement, were decided 2026-12-24.
Comparing word runs rather than whole strings catches split f-strings (D3).
