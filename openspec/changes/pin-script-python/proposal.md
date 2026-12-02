# Proposal: pin-script-python

## Why

troupe now supports exactly two Pythons, the current CPython release and the one before it (3.14 and 3.15 today;
troupe's `contributing/releasing.md`, "Supported Python versions", troupe-run/troupe#593). The guard's tests still run
3.12 to 3.15, and that wide matrix exists only because several delivered scripts run on whatever `python3` the runner
or the contributor's machine has (Ubuntu 24.04's 3.12): CI steps call `python3 scripts/...` before uv is set up,
Claude's review runs 15 inline steps with `shell: python3 {0}`, and the git and Claude hooks run
`uv run --no-project python`, which takes any interpreter uv finds. troupe keeps a per-file `py312` ruff target for
those files for the same reason.

The owner decided on #455 (2026-12-02): rather than keep a Linux 3.12 leg, **pin every place the delivered scripts
run to the supported Python, from one source, and drop 3.12**. Then the matrix halves (#454 is a macOS leg that
never gets a runner), and a delivered script can use the standard library of the version it actually runs on.

## What Changes

- **One source:** this repository's `pyproject.toml` `requires-python` lower bound (`>=3.14`) is the supported
  Python for every script here and every script it delivers. ruff's `target-version` (`py314`) and mypy's
  `python_version` (`3.14`) name it too.
- **Workflows:** no step runs Python with the runner's own `python3`. A step that did sets up uv first and runs
  `uv run --no-config --no-project --python 3.14 scripts/...`, so it reads no uv settings from the checkout; each
  inline Python step in `claude-review.yml` uses `shell: uv run --no-config --no-project --python 3.14 python {0}`,
  with uv set up first in its job. Every `uv run --no-project` in a
  workflow names `--python 3.14`. setup-uv pins that said `3.12` say `3.14`. This covers the delivered workflows
  (`claude-review.yml`, `mutation-pr.yml`, `guard.yml`) and this repository's own (`ci.yml`, `tofu.yml`,
  `mutation.yml`, `schedules.yml`, `auto-merge.yml`, `dependabot-issues.yml`).
- **Hooks:** the delivered git hooks and `.claude/settings.json` run
  `uv run --quiet --no-project --python 3.14 python ...`.
- **guard-tests** runs 3.14 and 3.15 on every OS (Linux 3.15 stays with the `check` job's coverage leg). Its comment
  names the rule and troupe's `contributing/releasing.md`, not versions.
- **The check fails on drift:** a test reads the source and fails, naming the file and line, when any `--python` pin
  in a workflow, hook or `settings.json` differs from it, when a workflow's setup-uv `python-version` or the
  guard-tests matrix names a version outside the supported pair, when the matrix's lowest isn't the source, when
  ruff's or mypy's target differs, or when any workflow runs bare `python3`.
- **Order across repositories:** troupe's agreement check (a troupe follow-up) requires the pin delivered from here
  to be one of troupe's supported versions. Each October, infrastructure moves its pin first, to troupe's current
  highest version, and only then does troupe drop its oldest.
- **BREAKING (contributors):** the hooks need Python 3.14 available to uv. uv downloads it when online; offline,
  a machine without 3.14 gets uv's "no interpreter found" until it has one. Anyone developing troupe already needs
  3.14.
- `openspec/config.yaml`'s "The guard is Python 3.12+" and the delivered scripts' "Python 3.12+" docstrings name
  the pinned version's rule instead.

## Capabilities

### New Capabilities
- `python-pin`: which Python this repository's scripts and the scripts it delivers run on, the one place it's
  declared, how every workflow step and hook names it, and the check that fails when one drifts.

### Modified Capabilities
- `ci-apply`: "One CI leg runs the coverage and audit gates" no longer requires a Linux 3.12 guard leg.
- `development-workflow`: "Guardrails behave the same on every platform" stops naming versions ("3.12 to 3.15
  today") and says where the supported versions are declared.

## Impact

- Delivered files change (`.githooks/*`, `.claude/settings.json`, `guard.yml`, `claude-review.yml`, `mutation-pr.yml`,
  and the docstrings of `mutation_*.py`): the plan delivers them to troupe and website (`mutation-pr.yml` and its
  scripts to troupe only), and needs the owner's approval.
- `pyproject.toml` and `uv.lock` (requires-python), ruff and mypy targets; any `UP` fixes ruff's py314 target asks
  for in `scripts/`.
- Follow-ups in other repositories, run by the owner: troupe's own `ci.yml` (queue_passed, check_range,
  check_result), `release.yml` (release_tags, release_notes), `release-install-check.yml` (release_check_report and
  an inline `python3 -c`); troupe's agreement check (delivered pin, `OLD_TARGET`/`_RUNNER_PYTHON` and the py312
  per-file list removed); website's `ci.yml` (queue_passed) and `dependency-report.yml` (quality_gates.py).
