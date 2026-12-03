# Proposal: check a delivery against each target's main before the apply

## Why

On 2026-12-03, two applies broke troupe's `main` after a clean plan and a green infrastructure PR:

- **#456** (Python 3.14 pins in the delivered hooks, settings and workflows) failed troupe's python-support tests
  (`scripts/tests/workspace/unit/test_python_versions.py`), which edit delivered hooks and move delivered pins.
- **#458** delivered `scripts/runner_capacity.py`. The same test file then failed: "pyproject.toml doesn't list
  scripts/runner_capacity.py in [tool.ruff] extend-exclude". troupe's ruff itself passed, because it force-excludes.

Nothing in infrastructure runs a target's checks on what the delivery will make of that target's `main`. So such a
break shows only after the apply, on the target's own CI. By then it has turned `main` red and dropped queued pull
requests (troupe#615, fixed by troupe#616). The owner decided to fix this class of break centrally, in two halves
(2026-12-03). This is infrastructure's half (#460). troupe's half (troupe#622) takes troupe's delivered-file lists
from `guard-delivery.json`.

## What Changes

- A new CI job, **delivery preview**, runs on every infrastructure pull request that's ready for review, in the
  merge queue, and on each push to `main`. For each guard target it works out what the delivery would write. It
  evaluates the same OpenTofu locals that `github_repository_file.guard` and `.dependabot` read, so no list of
  files is kept twice. It then compares that with the target's `main`, and for each target that would change, it
  checks out the target's `main`, writes the delivered contents over it (and removes any file the delivery would
  drop), and runs the target's **delivery entry point**. A target the delivery doesn't change is skipped, with a notice.
- Each target runs its own fast checks through one entry point that the target owns (owner decision,
  2026-12-03): `uv run scripts/check.py --delivery`, run from the target's root after the overlay. Exit 0 means pass.
  Infrastructure keeps no table of other repositories' commands. What each target runs is that target's choice. The
  set agreed with the owner on 2026-12-03:
  - **troupe** (troupe#622): `ruff check`, `ruff format --check`, `mypy` on `scripts/`, pytest on
    `scripts/tests/unit` and `scripts/tests/workspace/unit`, and the 4 integration tests that read delivered files.
  - **website** (a website issue): its `check.py` tests (`python -m unittest discover -s scripts/tests`). eslint and
    prettier never read a delivered file.
- A failure fails the job, naming the target and the entry point, and shows its output. A target with no
  `scripts/check.py` is an error naming the target, never a skip.
- The targets' entry points merge first, then this change.
- A new required check, `delivery preview`, on infrastructure. It reports on every run, so a pull request that
  changes no delivered file passes it, the way `guard tests` passes when its legs are skipped.
- The evaluation of the delivery locals moves from `scripts/tests/test_delivery_targets.py`'s fixture into a
  script (`scripts/delivery_preview.py`), which the test then uses. That way the test and the job read the same
  thing.
- `docs/development-workflow.md` gains a section on the preview: what it runs, where the checks are declared, and
  what to do when it fails.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `guard-delivery`: adds a requirement that a delivery is checked against each target's `main` before it can be
  merged.
- `ci-apply`: adds `delivery preview` to the required checks, and says when it runs.

## Impact

- `.github/workflows/ci.yml`: the new jobs.
- `scripts/delivery_preview.py` (new), `scripts/tests/` (its tests, and `test_delivery_targets.py` reading it).
- `tofu/required-checks.json`: a new required check on infrastructure. **The owner approves its plan**, and after
  the apply every open infrastructure pull request needs a fresh run to report it.
- `docs/development-workflow.md`.
- The targets are untouched. The job reads their public `main` and writes nothing to them.
- Run time: about a minute when no target changes (tofu evaluation and a shallow clone). With a troupe delivery, a
  few minutes (troupe's `uv sync` and unit tests).
