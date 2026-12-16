# Tasks

## 1. Proof before the hooks change

- [x] 1.1 Record here the evidence that the guard's tests pass on 3.15 (run 49766635975's macOS and Windows 3.15
  legs; the `check` job on Linux 3.15) and that a fresh uv resolves 3.15 on macOS (empty install dir and cache,
  `only-managed`: CPython 3.15.3 downloaded and ran).
  Done 2026-12-16: run 49766635975 (PR head `41e96ae`) passed `guard tests (macos-latest, Python 3.15)` and
  `(windows-latest, Python 3.15)`. On macOS arm64 with uv 0.13.15, `env -i` with an empty `HOME`,
  `UV_PYTHON_INSTALL_DIR` and `UV_CACHE_DIR`, and `UV_PYTHON_PREFERENCE=only-managed`,
  `uv run --quiet --no-project --python 3.15 python -c 'import sys; print(sys.version)'` printed
  `3.15.3 (main, Dec 11 2026, ...)` from the fresh install directory. ruff 0.17.7 (`--target-version py315`) and
  mypy 2.4.1 (`--python-version 3.15`) both accept the new targets.
- [x] 1.2 Repeat the fresh-machine check on Linux: in a clean container with only uv (no Python), run the SessionStart
  hook command as `.claude/settings.json` will write it, against this repository's `scripts/guard.py`; it downloads
  3.15 and exits 0. Record the image, uv version and output here.
  Done 2026-12-16 in `ghcr.io/astral-sh/uv:0.13.15-debian-slim` (linux aarch64), with git installed from apt and
  no Python on `PATH` or installed for uv (`uv python list --only-installed` empty), on a fresh clone of
  infrastructure `main` (the guard is unchanged by this change). Run as the hooks write it,
  `uv run --quiet --no-project --python 3.15 python "${CLAUDE_PROJECT_DIR}/scripts/guard.py" ...`, uv downloaded
  `cpython-3.15.3-linux-aarch64-gnu`. Then `claude-session-start` exited 0 with its context, `claude-pre-tool-use`
  on `git status` exited 0 with no decision, and on `gh pr merge 1 --rebase` it denied with the owner-only refusal.
  (An earlier run without git failed in the guard's `git` call, which is the container's gap, not the version's.)

## 2. The rule, written once

- [x] 2.1 Rewrite `docs/tool-versions.md`'s "The guard's Python version" as "Supported Python": one supported Python,
  the transition period for the next (both versions until an end the owner sets and the section records, then the
  older is dropped), infrastructure moves first, and how each place is held to it (design D1). Point the README,
  `docs/development-workflow.md`, `ci.yml`'s comment and `python_pin.py`'s `RULE` at it. The docs size gate passes.

  Done 2026-12-16: "Supported Python" holds the rule, a line recording the transition under way (none), the 3.16
  steps, and how each place is held to it. The README, `docs/development-workflow.md` (its section and link now
  "Supported Python"), `ci.yml`'s comment and `python_pin.RULE` point at it. Size gate: task 4.4.
## 3. The check follows the rule

- [x] 3.1 Tests first in `scripts/tests/test_python_pin.py`, one per python-pin scenario that changes: the tree moved
  to 3.15 passes; `["3.15"]` passes; `["3.15", "3.16"]` passes and allows either in setup-uv; `["3.14", "3.15"]` under
  `>=3.15` fails naming both permitted matrices; a setup-uv `"3.14"` under `["3.15"]` fails; a missed hook pin fails
  naming the new version. See them fail.
  Done 2026-12-16: written before 3.2; against the old `python_pin.py`, 30 of the file's tests failed (the matrix
  `["3.15"]` was refused, and the repository still named 3.14). Added beyond the list: a transition's setup-uv pin
  beyond the next version fails, and a wrong matrix holds setup-uv pins to the supported Python alone, so the matrix
  that kept a stale version can't let it through.
- [x] 3.2 Change `scripts/python_pin.py`'s matrix rule to `[S]` or `[S, S+1]`, setup-uv pins to the versions the
  matrix names, and its messages to name the rule's section (design D2); the tests from 3.1 pass.

  Done 2026-12-16: `_matrix` returns the matrix's problems and the versions setup-uv may name; messages name
  `docs/tool-versions.md, "Supported Python"`. `uv run pytest scripts/tests/test_python_pin.py`: 39 passed once
  task 4 moved the repository.
## 4. Move every pin to 3.15

- [x] 4.1 `pyproject.toml`: `requires-python = ">=3.15"`, ruff `py315`, mypy `3.15`; refresh `uv.lock` only if uv
  requires it, checked by package (no unrelated entries move).
  Done 2026-12-16: `uv lock` was needed (`uv lock --check` failed on the bound). Compared by package against
  `HEAD`: no package added, removed or changed version; only `requires-python` and the cp314 wheels and markers
  went.
- [x] 4.2 `--python 3.14` → `3.15` in `.githooks/*`, `.claude/settings.json`, every workflow, every script's usage
  line, every test that asserts a pin, `README.md` and `docs/`; `ci.yml`'s matrix `["3.15"]` with the exclude kept
  (design D2), and its test asserting macOS and Windows on 3.15 with no Linux leg. Leave dated history as it is
  (design D4).
  Done 2026-12-16: every `--python 3.14` and setup-uv `python-version: "3.14"` (auto-merge, dependabot-issues,
  mutation, openspec-pin, schedules, tofu-pr-plan, tofu) is 3.15; `ci.yml`'s matrix is `["3.15"]`, exclude kept;
  `test_ci_workflow.py` asserts exactly macOS and Windows on the supported Python, that the `check` job's pin is
  the matrix's newest, and that the kept Linux exclude gives Linux on the older version a leg in a transition. The
  README's leg counts ("five", troupe's "twelve") went, so they can't go stale again.
- [x] 4.3 Regenerate `tofu/claude-settings/*.json` with `scripts/claude_settings.py` (not by hand); its test passes and
  each copy names `--python 3.15`.
  Done 2026-12-16: `uv run scripts/claude_settings.py` rewrote the three copies; each names
  `--no-project --python 3.15 python` three times (SessionStart and both PreToolUse hooks); its 34 tests pass.
- [x] 4.4 `git grep -n '3\.14\|py314'` outside `openspec/changes/archive`: list every remaining hit in the pull
  request with why it stays (history); `uv run scripts/python_pin.py` exits 0 and the full `uv run scripts/check.py`
  passes (with the slot).

  Done 2026-12-16: `uv run scripts/python_pin.py` exits 0; the full check passed in commit `c6be2249`'s hook (all
  gates; 5147 passed, 25 skipped, 267 s). What still names 3.14, all history: dated CI run names in
  `scripts/tests/fixtures/auto_merge/` and `runner-capacity/` and the tests reading them
  (`test_auto_merge_requeue.py`, `test_runner_capacity.py`); `test_python_pin.py` feeding the check stale versions;
  the auto-merge spec's troupe#708 scenario; archived changes.
## 5. Delivery

- [x] 5.1 Name in the pull request the delivered files that change (hooks, `.claude/settings.json` per target, the
  delivered workflows' pins), that no required check changes (design D5), and the landing order: this, the apply,
  the delivered-hook check (workflow follow-up), then troupe#822.

  Done 2026-12-16: the pull request's "Delivery" section names the delivered files (the three git hooks, each
  target's `.claude/settings.json`, `guard.yml`, `claude-review.yml`, `rerun-capacity.yml`, `mutation-pr.yml` to
  troupe only, and `scripts/runner_capacity.py`'s usage lines), says no required check changes, and gives the order.
## 6. website and claude-plugins

- [x] 6.1 Send the coordinator a brief for each repository's own worker: the files there that name 3.14 and what each
  becomes (owner decision, 2026-12-16: those changes are made by their own workers, not from this worktree).
  Done 2026-12-16: sent to the coordinator. website: its own `ci.yml`, `dependency-report.yml`,
  `scripts/queue_passed.py`, `scripts/check.py`, `scripts/tests/test_workflows.py`, two vitest files, README and
  `quality-check` spec. claude-plugins: the inline `requires-python` of `scripts/check.py`, `openspec_pinned.py` and
  `catalogue.py`.

## Workflow follow-up

- After the apply (owner's approval), for troupe, website and claude-plugins: compare each delivered hook and
  settings file on `main` with the source, run each hook command as written in a fresh clone (SessionStart; PreToolUse
  allowing `git status` and refusing a known-refused command; `commit-msg` on a valid message), and SessionStart once in
  a clean Linux container (design D6). Report to the coordinator. Recorded on #589, since it follows the merge.
- Archive on the branch and run the full check before the plan reaches the owner; push nothing after it's approved.
- After the merge and apply: the delivered-hook check above, then tell the coordinator troupe#822 can land; close #589 once website's and claude-plugins' pull requests have
  merged, with a comment naming the three pull requests and the archived change.
