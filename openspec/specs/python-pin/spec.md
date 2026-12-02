# python-pin Specification

## Purpose

Which Python this repository's scripts, and the scripts and inline steps it delivers to other repositories, run on:
the one place it's declared, how every workflow step and hook names it, and the check that fails when one drifts.

## Requirements

### Requirement: The supported Python is declared in one place
The lower bound of `requires-python` in this repository's `pyproject.toml` SHALL be the supported Python: the version
every script here and every delivered script runs on. ruff's target version and mypy's Python version SHALL name it.
It SHALL be one of the Python versions troupe supports (troupe's `contributing/releasing.md`).

#### Scenario: The tools target the supported Python
- **WHEN** `pyproject.toml` declares `requires-python = ">=3.14"`
- **THEN** ruff's target version is `py314` and mypy's Python version is `3.14`, or the check fails naming the
  setting and the value it needs

### Requirement: No workflow runs the runner's own Python
No step of a workflow in this repository, delivered or its own, SHALL run Python with the runner's own interpreter.
A step that runs a script or inline Python SHALL do it through uv, set up earlier in its job, naming the supported
Python and reading no uv settings from the checkout: `uv run --no-config --no-project --python <supported> ...`, or as
a step's `shell`.

#### Scenario: A script step before the project is installed
- **WHEN** a CI step runs `scripts/queue_passed.py` before anything is installed
- **THEN** its job sets up uv first, and the step runs `uv run --no-config --no-project --python 3.14 scripts/queue_passed.py`

#### Scenario: Claude's review runs inline Python
- **WHEN** a step of `claude-review.yml` runs inline Python
- **THEN** its shell is `uv run --no-config --no-project --python 3.14 python {0}`, and uv is set up before anything
  is checked out in its job

#### Scenario: A pull request adds a uv.toml
- **WHEN** a pull request adds a `uv.toml` that sets a Python download mirror, and Claude's review runs on it
- **THEN** no step of the review reads it: uv's setup runs before the checkout, and every inline step's uv ignores
  configuration files

#### Scenario: A bare python3 is added
- **WHEN** a change adds `python3 scripts/plan_needed.py` to a workflow step
- **THEN** the check fails, naming the workflow and line, and saying to run it with
  `uv run --no-config --no-project --python 3.14`

### Requirement: The hooks run on the supported Python
The delivered git hooks and the Claude Code hooks in `.claude/settings.json` SHALL run the guard with
`uv run --quiet --no-project --python <supported> python`, so the guard runs on the same Python on every contributor's
machine and in CI, whatever else is installed.

#### Scenario: A commit on a machine with several Pythons
- **WHEN** a contributor with Python 3.12, 3.14 and 3.15 installed commits in a governed repository
- **THEN** the pre-commit hook runs the guard on Python 3.14

#### Scenario: The supported Python isn't installed
- **WHEN** a hook runs where uv can find no Python 3.14 and can't download one
- **THEN** the hook fails with uv's error naming the version, rather than running the guard on another Python

### Requirement: Every pin agrees with the declared Python
This repository's check SHALL fail, naming the file, the line and the value it needs, when a `--python` pin in a
workflow, a git hook or `.claude/settings.json` differs from the supported Python, or when a `uv run --no-project` in
one of them names no `--python`, or when such a call in a workflow names no `--no-config`. The guard's test matrix SHALL name two versions, the lowest being the supported
Python, and each setup-uv `python-version` SHALL be one of them.

#### Scenario: One pin is missed when the version moves
- **WHEN** `requires-python` moves to `>=3.15` and `.githooks/pre-push` still names `--python 3.14`
- **THEN** the check fails, naming `.githooks/pre-push`, its line, and `3.15`

#### Scenario: A pin names no version
- **WHEN** a workflow step runs `uv run --no-config --no-project scripts/oob.py --ci`
- **THEN** the check fails, naming the workflow and line, and saying to add `--python 3.14`

#### Scenario: A workflow call reads the checkout's uv settings
- **WHEN** a workflow step runs `uv run --no-project --python 3.14 scripts/oob.py --ci`
- **THEN** the check fails, naming the workflow and line, and saying to add `--no-config`; a git hook's call, which
  runs on the contributor's machine with their uv settings, needs none

#### Scenario: A setup-uv pin outside the supported versions
- **WHEN** a workflow's setup-uv step names `python-version: "3.12"`
- **THEN** the check fails, naming the workflow and line, and the versions it may name

#### Scenario: The matrix doesn't start at the supported Python
- **WHEN** the guard's test matrix names `["3.13", "3.14"]` while `requires-python` is `>=3.14`
- **THEN** the check fails, naming `.github/workflows/ci.yml` and the matrix it needs, `["3.14", "3.15"]`

### Requirement: The guard's tests run on troupe's supported Pythons
The guard's tests SHALL run on exactly the Python versions troupe supports, on Linux, macOS and Windows, with Linux on
the newest covered by the `check` job. The workflow's comment SHALL name where the versions are decided (troupe's
`contributing/releasing.md`, "Supported Python versions"), not the versions themselves.

#### Scenario: troupe supports 3.14 and 3.15
- **WHEN** the guard's tests run
- **THEN** they run on 3.14 and 3.15 on macOS and Windows, and on 3.14 on Linux, with the `check` job testing Linux on
  3.15

### Requirement: infrastructure moves its pin before troupe drops a version
When troupe's supported versions move (each October, adding the new release and dropping the oldest), this
repository SHALL first move its supported Python, and its guard-test matrix, to versions troupe supports both before
and after the move: its lowest becomes troupe's current highest. Only then SHALL troupe drop its oldest version.
troupe's agreement check requires the delivered pin to be one of troupe's supported versions.

#### Scenario: troupe moves from 3.14–3.15 to 3.15–3.16
- **WHEN** troupe is about to support 3.15 and 3.16
- **THEN** this repository first moves its supported Python to 3.15, delivers the pins, and troupe's check still
  passes, since 3.15 is supported both before and after; troupe then drops 3.14
