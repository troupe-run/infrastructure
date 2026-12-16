## ADDED Requirements

### Requirement: One supported Python, with a transition period for the next
troupe-run SHALL support one Python version at a time. When a new CPython version releases, both it and the
supported version SHALL be tested for a transition period whose end the owner sets when it starts; at that end the
older SHALL be dropped. The rule SHALL be written once, in `docs/tool-versions.md` ("Supported Python"), and other
documents SHALL link to it rather than repeat it.

#### Scenario: Steady state
- **WHEN** no transition is under way and the supported Python is 3.15
- **THEN** every pin names 3.15, and the guard's tests run on 3.15 alone

#### Scenario: 3.16 releases
- **WHEN** CPython 3.16 releases and the owner starts a transition, setting its end
- **THEN** the guard's tests run on 3.15 and 3.16 until that end, while every pin still names 3.15; at the end,
  `requires-python` and every pin move to 3.16 and the tests run on 3.16 alone

### Requirement: The guard's tests run on the supported Python
The guard's tests SHALL run on the supported Python, and during a transition on the next version too, on Linux, macOS
and Windows, with Linux on the newest covered by the `check` job. The workflow's comment SHALL name where the rule is
written (`docs/tool-versions.md`, "Supported Python"), not the versions themselves.

#### Scenario: 3.15 alone
- **WHEN** the guard's tests run and the supported Python is 3.15, with no transition
- **THEN** they run on 3.15 on macOS and Windows, and the `check` job tests Linux on 3.15; no guard leg runs on Linux

#### Scenario: A transition to 3.16
- **WHEN** the guard's tests run during the transition from 3.15 to 3.16
- **THEN** they run on 3.15 and 3.16 on macOS and Windows, and on 3.15 on Linux, with the `check` job testing Linux on
  3.16

### Requirement: infrastructure moves its pin before troupe drops the older version
When a transition ends, this repository SHALL first move its supported Python, its pins and its guard-test matrix to
the new version, and deliver them, while troupe still supports both versions. Only then SHALL troupe drop the older
one. troupe's agreement check requires the delivered pin to be one of troupe's supported versions.

#### Scenario: troupe drops 3.14 (#589, troupe#822)
- **WHEN** troupe supports 3.14 and 3.15 and is about to drop 3.14
- **THEN** this repository first moves to 3.15 and the delivery lands; troupe's check still passes, since 3.15 is
  supported; troupe then drops 3.14

#### Scenario: The transition to 3.16 ends
- **WHEN** the transition's end comes, with troupe supporting 3.15 and 3.16
- **THEN** this repository moves to 3.16 and delivers it first, and troupe drops 3.15 afterwards

## MODIFIED Requirements

### Requirement: The supported Python is declared in one place
The lower bound of `requires-python` in this repository's `pyproject.toml` SHALL be the supported Python: the version
every script here and every delivered script runs on. ruff's target version and mypy's Python version SHALL name it.
It SHALL be one of the Python versions troupe supports (troupe's `contributing/releasing.md`).

#### Scenario: The tools target the supported Python
- **WHEN** `pyproject.toml` declares `requires-python = ">=3.15"`
- **THEN** ruff's target version is `py315` and mypy's Python version is `3.15`, or the check fails naming the
  setting and the value it needs

### Requirement: No workflow runs the runner's own Python
No step of a workflow in this repository, delivered or its own, SHALL run Python with the runner's own interpreter.
A step that runs a script or inline Python SHALL do it through uv, set up earlier in its job, naming the supported
Python and reading no uv settings from the checkout: `uv run --no-config --no-project --python <supported> ...`, or as
a step's `shell`.

#### Scenario: A script step before the project is installed
- **WHEN** a CI step runs `scripts/queue_passed.py` before anything is installed
- **THEN** its job sets up uv first, and the step runs `uv run --no-config --no-project --python 3.15 scripts/queue_passed.py`

#### Scenario: Claude's review runs inline Python
- **WHEN** a step of `claude-review.yml` runs inline Python
- **THEN** its shell is `uv run --no-config --no-project --python 3.15 python {0}`, and uv is set up before anything
  is checked out in its job

#### Scenario: A pull request adds a uv.toml
- **WHEN** a pull request adds a `uv.toml` that sets a Python download mirror, and Claude's review runs on it
- **THEN** no step of the review reads it: uv's setup runs before the checkout, and every inline step's uv ignores
  configuration files

#### Scenario: A bare python3 is added
- **WHEN** a change adds `python3 scripts/plan_needed.py` to a workflow step
- **THEN** the check fails, naming the workflow and line, and saying to run it with
  `uv run --no-config --no-project --python 3.15`

### Requirement: The hooks run on the supported Python
The delivered git hooks and the Claude Code hooks in `.claude/settings.json` SHALL run the guard with
`uv run --quiet --no-project --python <supported> python`, so the guard runs on the same Python on every contributor's
machine and in CI, whatever else is installed.

#### Scenario: A commit on a machine with several Pythons
- **WHEN** a contributor with Python 3.12, 3.14 and 3.15 installed commits in a governed repository
- **THEN** the pre-commit hook runs the guard on Python 3.15

#### Scenario: The supported Python isn't installed
- **WHEN** a hook runs where uv can find no Python 3.15 and can't download one
- **THEN** the hook fails with uv's error naming the version, rather than running the guard on another Python

#### Scenario: A fresh machine
- **WHEN** a hook runs on a machine with uv and no Python 3.15, online
- **THEN** uv downloads 3.15 and the hook runs the guard on it

### Requirement: Every pin agrees with the declared Python
This repository's check SHALL fail, naming the file, the line and the value it needs, when a `--python` pin in a
workflow, a git hook or `.claude/settings.json` differs from the supported Python, when such a `uv run --no-project`
names no `--python`, or when one in a workflow names no `--no-config`. The guard's test matrix SHALL name the
supported Python alone, or it then the next version during a transition. Each setup-uv `python-version` SHALL be one
the matrix names.

#### Scenario: One pin is missed when the version moves
- **WHEN** `requires-python` moves to `>=3.16` and `.githooks/pre-push` still names `--python 3.15`
- **THEN** the check fails, naming `.githooks/pre-push`, its line, and `3.16`

#### Scenario: A pin names no version
- **WHEN** a workflow step runs `uv run --no-config --no-project scripts/oob.py --ci`
- **THEN** the check fails, naming the workflow and line, and saying to add `--python 3.15`

#### Scenario: A workflow call reads the checkout's uv settings
- **WHEN** a workflow step runs `uv run --no-project --python 3.15 scripts/oob.py --ci`
- **THEN** the check fails, naming the workflow and line, and saying to add `--no-config`; a git hook's call, which
  runs on the contributor's machine with their uv settings, needs none

#### Scenario: A setup-uv pin outside the supported versions
- **WHEN** the matrix names `["3.15"]` and a workflow's setup-uv step names `python-version: "3.14"`
- **THEN** the check fails, naming the workflow and line, and the versions it may name

#### Scenario: The matrix doesn't start at the supported Python
- **WHEN** the guard's test matrix names `["3.14", "3.15"]` while `requires-python` is `>=3.15`
- **THEN** the check fails, naming `.github/workflows/ci.yml` and the matrices it may be, `["3.15"]`, or
  `["3.15", "3.16"]` during a transition

#### Scenario: A transition's matrix
- **WHEN** the guard's test matrix names `["3.15", "3.16"]` while `requires-python` is `>=3.15`
- **THEN** the check passes, and a setup-uv step may name either version

## REMOVED Requirements

### Requirement: The guard's tests run on troupe's supported Pythons
**Reason**: There is one supported Python, with a transition period for the next (#589; owner, 2026-12-16), not
troupe's two versions.
**Migration**: "The guard's tests run on the supported Python" replaces it.

### Requirement: infrastructure moves its pin before troupe drops a version
**Reason**: Versions now move at the end of a transition, not each October by adding one and dropping one.
**Migration**: "infrastructure moves its pin before troupe drops the older version" replaces it.
