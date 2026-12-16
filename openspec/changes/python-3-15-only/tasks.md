# Tasks

## 1. Proof before the hooks change

- [ ] 1.1 Record here the evidence that the guard's tests pass on 3.15 (run 49766635975's macOS and Windows 3.15
  legs; the `check` job on Linux 3.15) and that a fresh uv resolves 3.15 on macOS (empty install dir and cache,
  `only-managed`: CPython 3.15.3 downloaded and ran).
- [ ] 1.2 Repeat the fresh-machine check on Linux: in a clean container with only uv (no Python), run the SessionStart
  hook command as `.claude/settings.json` will write it, against this repository's `scripts/guard.py`; it downloads
  3.15 and exits 0. Record the image, uv version and output here.

## 2. The rule, written once

- [ ] 2.1 Rewrite `docs/tool-versions.md`'s "The guard's Python version" as "Supported Python": one supported Python,
  the transition period for the next (both versions until an end the owner sets and the section records, then the
  older is dropped), infrastructure moves first, and how each place is held to it (design D1). Point the README,
  `docs/development-workflow.md`, `ci.yml`'s comment and `python_pin.py`'s `RULE` at it. The docs size gate passes.

## 3. The check follows the rule

- [ ] 3.1 Tests first in `scripts/tests/test_python_pin.py`, one per python-pin scenario that changes: the tree moved
  to 3.15 passes; `["3.15"]` passes; `["3.15", "3.16"]` passes and allows either in setup-uv; `["3.14", "3.15"]` under
  `>=3.15` fails naming both permitted matrices; a setup-uv `"3.14"` under `["3.15"]` fails; a missed hook pin fails
  naming the new version. See them fail.
- [ ] 3.2 Change `scripts/python_pin.py`'s matrix rule to `[S]` or `[S, S+1]`, setup-uv pins to the versions the
  matrix names, and its messages to name the rule's section (design D2); the tests from 3.1 pass.

## 4. Move every pin to 3.15

- [ ] 4.1 `pyproject.toml`: `requires-python = ">=3.15"`, ruff `py315`, mypy `3.15`; refresh `uv.lock` only if uv
  requires it, checked by package (no unrelated entries move).
- [ ] 4.2 `--python 3.14` → `3.15` in `.githooks/*`, `.claude/settings.json`, every workflow, every script's usage
  line, every test that asserts a pin, `README.md` and `docs/`; `ci.yml`'s matrix `["3.15"]` with the exclude kept
  (design D2), and its test asserting macOS and Windows on 3.15 with no Linux leg. Leave dated history as it is
  (design D4).
- [ ] 4.3 Regenerate `tofu/claude-settings/*.json` with `scripts/claude_settings.py` (not by hand); its test passes and
  each copy names `--python 3.15`.
- [ ] 4.4 `git grep -n '3\.14\|py314'` outside `openspec/changes/archive`: list every remaining hit in the pull
  request with why it stays (history); `uv run scripts/python_pin.py` exits 0 and the full `uv run scripts/check.py`
  passes (with the slot).

## 5. Delivery

- [ ] 5.1 Name in the pull request the delivered files that change (hooks, `.claude/settings.json` per target, the
  delivered workflows' pins), that no required check changes (design D5), and the landing order: this, the apply,
  task 5.2, then troupe#822.
- [ ] 5.2 After the apply (owner's approval), for troupe, website and claude-plugins: compare each delivered hook and
  settings file on `main` with the source, run each hook command as written in a fresh clone (SessionStart; PreToolUse
  allowing `git status` and refusing a known-refused command; `commit-msg` on a valid message), and SessionStart once in
  a clean Linux container (design D6). Report to the coordinator. (After the merge, so recorded on #589, not here.)

## 6. website and claude-plugins

- [ ] 6.1 website: a pull request (own OpenSpec change, "part of troupe-run/infrastructure#589") moving its own
  `ci.yml`, `dependency-report.yml`, `scripts/queue_passed.py`, `scripts/check.py`'s inline bound, tests, README and
  `quality-check` spec to 3.15, linking the rule. Its checks pass.
- [ ] 6.2 claude-plugins: a pull request (same form) moving the inline `requires-python` of `scripts/check.py`,
  `openspec_pinned.py` and `catalogue.py` to `>=3.15`. Its checks pass.

## Workflow follow-up

- Archive on the branch and run the full check before the plan reaches the owner; push nothing after it's approved.
- After the merge and apply: task 5.2, then tell the coordinator troupe#822 can land; close #589 once 6.1 and 6.2 have
  merged, with a comment naming the three pull requests and the archived change.
