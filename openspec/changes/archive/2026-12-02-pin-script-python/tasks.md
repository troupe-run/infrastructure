# Tasks: pin-script-python

## 1. The check first (design D5)

- [x] 1.1 Write `scripts/python_pin.py` (`problems(root)`) and `scripts/tests/test_python_pin.py`: one test per rule
      on a temporary tree (tool targets, a wrong `--python`, a `uv run --no-project` without `--python`, a bare
      `python3` command and `shell:`, a matrix not starting at the source or not two versions, a setup-uv version
      outside the pair, a malformed `requires-python`), and one asserting this repository has no problems.
      Verify: run the repository test on the current tree and see it fail, listing every pin this change moves.

## 2. The source and the tools (D1)

- [x] 2.1 `pyproject.toml`: `requires-python = ">=3.14"`, ruff `py314`, mypy `3.14`; `uv lock` re-resolves only the
      bound (diff `uv.lock` by package: no version changes). Apply ruff's py314 fixes (UP037).
      Verify: `uv run ruff check scripts` and `uv run mypy` clean.
- [x] 2.2 `openspec/config.yaml`'s "The guard is Python 3.12+", and the "Python 3.12+" docstrings of
      `mutation_pr.py`, `mutation_report.py`, `mutation_run.py`, `mutation_settings.py`, name the pinned Python
      (spec: python-pin) instead. Verify: `grep -rn "3\.12" scripts/*.py openspec/config.yaml` finds none of them.

## 3. Hooks (D4)

- [x] 3.1 `.githooks/{pre-commit,commit-msg,pre-push}` and `.claude/settings.json`: `uv run --quiet --no-project
      --python 3.14 python ...`. Verify: a commit here runs the hooks (the guard runs), and the pin test's hook rules
      pass.

## 4. Workflows (D2, D3, D6)

- [x] 4.1 `claude-review.yml`: setup-uv first in each job with inline Python, before any checkout (D3a); every
      `shell: python3 {0}` becomes `shell: uv run --no-config --no-project --python 3.14 python {0}`; update
      `test_claude_review_workflow.py`'s step fixtures. Verify: `uv run pytest scripts/tests/test_claude_review_workflow.py`.
- [x] 4.2 `mutation-pr.yml` and `mutation.yml`: every `python3` call through `uv run --no-config --no-project
      --python 3.14`, with setup-uv in each job that lacked it; `mutation.yml`'s issues job pins 3.14. Update
      `test_mutation_workflows.py`. Verify: `uv run pytest scripts/tests/test_mutation_workflows.py`.
- [x] 4.3 `ci.yml`: queue_passed and guard_tests_needed through uv (setup-uv on the push path and in
      `guard-tests-result`); `uv run --no-project` names `--python`; guard-tests matrix `["3.14", "3.15"]` with its
      comment naming the rule, not versions; the check job's comment. Update `test_ci_workflow.py`'s Linux-3.12 test.
      Verify: `uv run pytest scripts/tests/test_ci_workflow.py`.
- [x] 4.4 `tofu.yml`, `schedules.yml`, `auto-merge.yml`, `dependabot-issues.yml`, `guard.yml`: setup-uv pins 3.14;
      `python3` steps through uv; every `uv run --no-project` names `--python 3.14`. Update the tests that hold step
      commands (`test_dependabot_issues_workflow.py`, `test_plan_needed.py`). Verify: their tests pass.
- [x] 4.5 The usage lines in the docstrings of `queue_passed.py`, `guard_tests_needed.py`, `plan_target.py`,
      `main_ci.py`, `plan_needed.py` show the uv command. Verify: the pin test passes on the whole tree.

## 5. Docs and specs

- [x] 5.1 `docs/development-workflow.md`, README's setup and design D10's wording checked for "3.12" and the old
      matrix; say the hooks need the supported Python (uv fetches it). Verify: `grep -rn "3\.12" docs README.md`.

## 6. Whole check and evidence

- [x] 6.1 `uv run scripts/check.py` passes. Verify: its output.
- [x] 6.2 A real hook run on this machine with the pin: `uv run --quiet --no-project --python 3.14 python -c
      'import sys; print(sys.version)'` prints 3.14, and a commit's hooks pass.
- [x] 6.3 The PR's CI: every guard-tests leg (3.14, 3.15; 3.14 on Linux) and Claude's review's jobs run green with
      the uv shells, and the PR plan shows only the expected deliveries. Verify: the run's links in the PR.
      Done on 7f48f77: CI (check and all five guard legs) https://github.com/troupe-run/infrastructure/actions/runs/46815518895,
      Claude's review https://github.com/troupe-run/infrastructure/actions/runs/46815518921, and the plan (0 to add,
      21 to change, 0 to destroy: the 21 guard file deliveries) https://github.com/troupe-run/infrastructure/actions/runs/46815518985.
- [x] 6.4 Report the follow-ups to the orchestrator: troupe's `ci.yml`, `release.yml`, `release-install-check.yml`
      and agreement check (design D7); website's `ci.yml` and `dependency-report.yml`.
