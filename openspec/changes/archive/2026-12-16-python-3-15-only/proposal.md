# Proposal

## Why

The owner decided on 2026-12-16 (#589): "make 3.15 the support version, and drop everything else. when 3.16 comes out
we can have a transition period". Today this repository pins 3.14 everywhere it runs Python, delivers 3.14 pins to
troupe, website and claude-plugins (hooks, `.claude/settings.json`, workflows), and tests the guard on 3.14 and 3.15
on three OSes, which competes with troupe's CI for the Free plan's five macOS runners. troupe drops 3.14 in
troupe#822, and its check will then refuse a delivered 3.14 pin, so this side has to land and be delivered first.

## What Changes

- The supported Python becomes 3.15: `requires-python = ">=3.15"`, ruff `py315`, mypy `3.15`, and every `--python`
  pin in the git hooks, `.claude/settings.json`, each `tofu/claude-settings/<repo>.json` (regenerated), every
  workflow, and every script's usage line, test and doc that names one.
- The guard's tests run on 3.15 only, on macOS and Windows, with Linux covered by the `check` job (already 3.15). The
  matrix keeps its shape, so a transition adds one entry.
- **BREAKING** (for the policy, not an interface): the "two supported versions" rule goes. In steady state there is
  one supported Python. When a new CPython releases there is a transition period of a set length with both versions,
  after which the older is dropped. The rule is written once, centrally (design D1 names where), and the other places
  link to it rather than repeat it.
- `scripts/python_pin.py` holds the matrix to the new rule: either the supported Python alone, or it and the next
  version during a transition; each setup-uv `python-version` must be one the matrix names.
- website's and claude-plugins' own files that name 3.14 (not delivered ones) move to 3.15 in a pull request in each
  of those repositories, each part of #589.
- No required status check changes: every repository requires an aggregate (`guard tests`, troupe's `check`) that
  names no Python version, so no repository waits on a check that stops running.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `python-pin`: the supported Python is one version, with a transition period of both when a new one releases; the
  matrix check, the guard-test requirement and the "moves first" requirement change accordingly, and the 3.14
  examples become 3.15.
- `ci-apply`: the `check` job runs on the newest supported Python, and the guard's legs cover Linux only on a
  supported version the `check` job doesn't (none outside a transition).
- `development-workflow`: the guardrails run on every supported Python, as the central rule names it, rather than
  "each version troupe supports".

## Impact

- Files: `pyproject.toml`, `.githooks/*`, `.claude/settings.json`, `tofu/claude-settings/*.json`,
  `.github/workflows/*.yml`, `scripts/*.py` usage lines, `scripts/python_pin.py` and its tests, the CI and other
  workflow tests, `README.md`, `docs/tool-versions.md`, `docs/development-workflow.md`.
- Delivery: the apply delivers 3.15 hooks and workflows to troupe, website and claude-plugins. troupe's check accepts
  them while it still supports 3.14 and 3.15. The delivery preview in this pull request's CI runs each target's check
  with the new files.
- CI: two macOS and two Windows legs become one each, and the Linux guard leg goes (the `check` job covers Linux).
- Order: this pull request merges and is applied, the delivered hooks are checked, then troupe#822 lands. website's
  and claude-plugins' own pull requests are independent of both.
