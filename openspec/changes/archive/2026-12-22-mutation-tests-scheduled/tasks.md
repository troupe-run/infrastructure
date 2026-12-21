# Tasks

## 1. The rename

- [x] 1.1 `test_mutation_workflows.py`: `WEEKLY` → `SCHEDULED`, `weekly_step` → `scheduled_step`, the `weekly` locals
  → `scheduled`, the four test names, the heading, docstrings and comment (proposal, What Changes). Verify:
  `grep -n -i weekly` on the file finds nothing (it doesn't).
- [x] 1.2 `test_mutation_incremental.py` and `test_mutation_report.py`: `weekly()` → `scheduled()`;
  `test_mutation_run.py`: the two test names; `test_mutation_issues.py`: the comment. Verify: `grep -n -i weekly` on the
  four files finds nothing (it doesn't).
- [x] 1.3 No assertion changes. Verify: `git diff --word-diff=porcelain main -- scripts/tests` changes only words that
  were "weekly"/"WEEKLY"/"Weekly" (alone or inside an identifier), and the same count of tests is collected before and
  after (`uv run pytest --collect-only -q` on the five files). Done: every removed word holds "weekly" and every
  added one "scheduled", apart from ruff format re-wrapping one comprehension and one assert in
  `test_both_runs_name_their_peaks_file_and_scripts_and_keep_the_file`; 264 tests collected before and after, the
  same ids with the rename applied.
- [x] 1.4 Sweep: `grep -rn -i weekly scripts/tests` lists only the dependency report, Dependabot, the OpenSpec pin
  check, website's link check (and its fixtures) and the auto-merge fixtures. Verify: the grep's output, listed in the
  PR body (it does: those files only, `troupe-675.json` among the auto-merge fixtures for a review's text).

## 2. Checks

- [x] 2.1 The five files' tests pass: `uv run pytest` on them. Verify: its output (255 passed, 9 skipped:
  the Linux-only containment tests and others CI runs).
- [x] 2.2 `uv run scripts/check.py` passes, with the slot. Verify: its output (all gates passed in the commit hook at
  c197f3d6, the full scope, in 176s).

## Workflow follow-up

- The PR body says the plan shows no change (no delivered file is touched).
- After the merge: comment on #641 with the PR and the archived change; check #641 closed and its card Done.
