# Commit checks

This is the part of the development workflow that says what a commit runs before it's made, and what a pull
request's CI scopes its check by. The guard's rules and the rest of the workflow are in
[development-workflow.md](development-workflow.md).

## What a commit runs

Before a commit, the guard runs `scripts/check.py`, the same check CI runs. It runs last, in the `commit-msg` hook,
once every rule that needs no test run has passed: the branch rules in `pre-commit`, then the message rules, which
read the message git has just written (#591), then the refusal for tracked changes the commit leaves out. A wrong commit type, a non-conventional message or a commit
that leaves out a tracked change is refused in seconds, with no check run. `git merge` runs only `commit-msg`, so a
merge commit runs the check too. Here the full check takes about 2-3
minutes on macOS, nearly all of it the tests, which run in 4 worker processes (`TEST_WORKERS` in `scripts/check.py`):
136 seconds at a load of 10-15 (measured 2026-11-16), against 564 seconds in one process. A fresh clone adds a
one-time dependency and provider download. Whatever runs is announced before it starts, its output streams as it runs,
and it's stopped and the commit refused after 30 minutes (`CHECK_TIMEOUT_SECONDS` in `scripts/guard_commits.py`), over
twice the longest passing check seen (#536).

For agents: Claude Code stops a foreground command after 600 seconds. A commit whose check can take minutes (troupe's
full check takes about 7 minutes, and longer under load, troupe#587) is run with `run_in_background`, or the tool
kills it and the guard's message saying why the commit was refused is lost (#459).

Here the check's gates are ruff, `ruff format --check`, `mypy --strict`, `mypy --platform win32` over the Python files
`tofu/guard_delivery.tf` delivers (troupe's and website's checks run on Windows, and this repository's Windows legs run
only the guard's tests, so a POSIX-only use in a delivered file is caught here: #369), the tests, `tofu fmt -check`,
`tofu validate` and `tflint` (rules in `.tflint.hcl`). CI always runs `tflint`; a local check on a machine without it
says the gate is skipped and how to install it, and runs the rest (lint-mutation design D2).

A repository can say that some paths need less than the full check, in `scripts/check-paths.toml`. The file is the
repository's own and isn't delivered, because what its tests read is its own knowledge:

```toml
version = 1

[skip]          # no gate reads these
paths = ["openspec/changes/archive/**"]

[scopes.docs]   # only the tests tagged `docs` read these
paths = ["docs/**", "plugins/runner-scripted/README.md"]

[scopes.vcs_git]  # a package; its suite and the core suite reach it
paths = ["packages/troupe-vcs-git/src/**", "packages/troupe-vcs-git/tests/**"]
tests = ["packages/troupe-vcs-git/tests/**", "packages/troupe/tests/**"]
```

- **Entries** are an exact path (`plugins/runner-scripted/README.md`) or a directory and everything under it
  (`docs/**`). No other wildcard is accepted.
- **Scopes may overlap.** A path in two scopes runs both. A path can't be both skipped and in a scope.
- **A scope's `tests`**, if it has one, lists the test directories it runs, each written `dir/**`. Every test under
  one counts as tagged with the scope (below). The list can't be empty or name a file, and `[skip]` has none.
- **Scope names** match `[a-z][a-z0-9_]*`, so each is a valid tag in any test runner. `none` and `full` are reserved.
- **Anything else is malformed**, and refuses the commit, naming the file, the problem and the fix. That includes
  other keys or tables, another `version`, and the bad entries above. A malformed file is never treated as missing.

The guard lists the staged paths with rename detection off, so a file moved from `src/` into `openspec/` counts by
both names. Then:

| Staged paths | What runs |
|---|---|
| all skipped | nothing; the guard says so, naming the skip entries and `scripts/check-paths.toml` |
| all skipped or in scopes | `scripts/check.py --scope <a> --scope <b>`, for every scope a path is in, sorted |
| any path in no group, none at all, or `scripts/check-paths.toml` itself | the full check |

**A comment-only Python change can run less** (#593). A repository opts in with a `[comments]` table naming declared
scopes, for example a scope with no paths that no test is tagged with, so it runs every gate and no tests:

```toml
[scopes.gates]
paths = []

[comments]
scopes = ["gates"]
```

A staged `.py` file is then comment-only when its `tokenize` stream, without its `#` comments and blank lines, equals
its version at HEAD. It runs the `[comments]` scopes in place of what its path needs, and the guard lists it as
`<path> (comments only)`; a path the declaration skips stays skipped. Some changes always count, and need what the
path needs:

- a docstring, which is a string the program reads (`__doc__`, an argparse description);
- a comment a tool reads: one containing `type:`, `noqa`, `pragma`, `mypy:`, `fmt:`, `pyright:`, `ruff:`, `isort:`,
  `pylint:` or `nosec` (`STEERING_COMMENT` in `scripts/guard_commits.py`), an encoding line or a shebang;
- a new or deleted file (a move is both), or one that doesn't tokenize at HEAD or staged.

Spacing inside a line isn't compared, since no program reads it; the scope's gates still lint it. With no `[comments]`
table, no file is read and nothing changes.

With no `scripts/check-paths.toml`, every commit runs the full check. A commit that changes the declaration always
runs the full check, so it can't widen itself and benefit in the same commit. This repository skips nothing (the size
gate measures `openspec/`, so it's a scope no test is tagged with), and scopes its declarations, OpenTofu
configuration and docs.

**It narrows only from a checked HEAD** (spec: commit-checks). The staged paths are what changed since HEAD, so
running only what they need is safe only if HEAD's own tree was checked. The guard trusts HEAD when its tree is in
`guard-checked-trees`, in the clone's git common dir (`git rev-parse --git-common-dir`), or when HEAD is on
`origin/main`, which CI and the merge queue passed. Otherwise it says why, and runs the full check:
"HEAD's tree isn't known checked, so the full check runs". That covers no HEAD yet, a record it can't read, and a HEAD no check judged: a rebase
replays commits without the hook, so the first commit after one runs the full check. Each check that passes, or is
skipped, appends the tree it judged. The record keeps its newest 500 trees once it passes 1,000 lines. It holds
trees, not commits, so an amend, or a `--fixup` folded by `git rebase --autosquash` onto the same base, ends on a
tree a check recorded. An OpenSpec change amended into the last commit
([pull-requests.md](pull-requests.md#working-on-a-pull-request)) therefore runs only what its moves and synced specs
need.

**CI gets the same answer from the same code.** A workflow pipes the changed paths into `check-scope`:

```bash
uv run --no-config --no-project --python 3.15 scripts/ci_paths.py --repository "$GITHUB_REPOSITORY" \
  --workflow ci.yml --job check --action "$ACTION" --base "$BASE" --head "$HEAD" --before "$BEFORE" \
  | uv run --no-config --no-project --python 3.15 scripts/guard.py check-scope >> "$GITHUB_OUTPUT"
```

`scripts/ci_paths.py`, delivered with the guard (spec: ci-paths), lists the pull request's whole diff
(`BASE...HEAD`, rename detection off). The one exception is a `synchronize` whose diff from the previous head
(`BEFORE..HEAD`) touches only `openspec/`, where the merge base with `BASE` hasn't moved and CI's workflow passed on
`BEFORE` with its `--job` run, not skipped as on a draft. It then lists only that push's diff, so an archive
amended into a ready pull request runs only what the archive needs. It reads CI's runs with `gh api` and the job's
`GH_TOKEN`. Anything it can't read means the whole diff, with a warning, and a notice says which diff it used and
why.

With `--base <rev>` (the pull request's base), `check-scope` judges comment-only files against the merge base of
`<rev>` and the checked-out head, as the commit hook judges them against HEAD. Without it, or when git can't find the
merge base, no file counts as comment-only.

It prints two lines:

| Decision | Output |
|---|---|
| nothing | `scope=none` and `check-args=` |
| scopes | `scope=api,docs` and `check-args=--scope api --scope docs` |
| full | `scope=full` and `check-args=` |

A job reports success when `scope` is `none`, and otherwise runs `uv run scripts/check.py <check-args>`. That keeps
a required check reporting even when nothing needs to run, which `paths-ignore` wouldn't. A malformed declaration
fails the step, prints the same message as the commit hook, and prints no answer. CI still decides two things for
itself: the base to compare against, and what to do when it can't work one out (a new branch, a force push, a shallow
history). Then it passes no paths, and the answer is `full`.

This repository's `ci.yml` asks in a `changes` job on each pull request. `check` is skipped (which counts as passed)
on `none`, runs `check.py` with the scopes it's given, and runs the full check when `changes` failed. The same job asks
`scripts/guard_tests_needed.py` whether the guard's tests must run on every OS and Python: only when a pull request
changes what they depend on (the guard's files, its tests, the declaration, the Python project or `ci.yml`). One
`guard tests` job reports for those legs, run or skipped. A draft runs neither until it's marked ready. A merge queue
runs everything on the commit it tests, and a push to `main` runs everything again only when the queue didn't pass
that exact commit (`scripts/queue_passed.py`; spec: ci-checks).

## A scope is a test tag

The guard passes scope names and doesn't know what they run. A repository that declares a scope makes its `check.py`
keep this contract, whatever language it's in:

- **Every gate still runs.** Linters, type checkers and `tofu validate` take seconds, so a scope can't skip a lint
  error. Only the tests, the slow part, are narrowed.
- **The tests narrow to those tagged with any of the scopes.**
- **A scope the declaration doesn't list is refused**, before any gate runs, naming the scope and the file.
- **A scope no test is tagged with passes**, after every other gate, and says there was nothing to test. The tag
  check below makes that safe: a test that read the scope's paths without the tag would fail the next full run. (pytest
  exits 5 when `-m` selects nothing, and this repository's `check.py` reads that as a pass, only in a scoped run.)

With pytest, the tag is a marker named for the scope: `@pytest.mark.docs` on a test, or `pytestmark = pytest.mark.docs`
on a module. `check.py` runs `pytest -m "api or docs"`, built by `guard.marker_expression`. This repository's
`check.py` takes `--scope` too, for the scopes above.

**Or the declaration tags whole directories.** Every test whose file is under one of a scope's `tests` directories
counts as tagged with it, for `-m` and for the tag check below, as if the marker were written on it. `guard_pytest`
adds the marker as the tests are collected, before `-m` selects, so a `--scope` run selects the same tests serially
and under pytest-xdist (`-n`), and no `check.py` changes. That's for selecting whole suites, such as a package's and
those that reach it, without a `pytestmark` in every module.

A `tests` entry that no collected test is under fails the run, so a renamed directory can't quietly stop a suite
running: a test named `scripts/check-paths.toml::scopes.<name>.tests[<i>]` fails, naming the scope, the entry and the
fix. It carries the scope's marker, so the scope's own run fails too, rather than passing with nothing to test. A
run given no paths (the full check, or any `--scope`) checks every entry. A run given paths checks only the entries
inside them, so running one file or one suite never fails for another. A run selecting a different scope doesn't
fail for it either; the full run does. The rule is `guard.directory_tags` and `guard.unmatched_tests`.

**Every test run checks the tags.** A test fails if it reads a file under a scope's paths without that scope's tag,
or reads a skipped path at all. The message names the test, the file and the tag to add. So a new test that reads
`docs/` can't be left out of the `docs` scope unnoticed: the next full run fails it. For pytest, the check is the
delivered plugin `scripts/guard_pytest.py`, loaded from the pytest configuration in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["scripts"]                  # wherever the repository keeps it on the path
addopts = ["-p", "guard_pytest"]
```

It registers each declared scope as a marker, so `--strict-markers` accepts them and the declaration is the one
list. It records each test's file reads through Python's `open` audit event, counting only files inside the
repository. A file opened while a module is collected (its imports, a module-level read, parameters built from a
file) counts for that module's tests only, whether the run is given no arguments, paths or node ids, with or without
xdist. Reads made by a subprocess the test starts aren't seen. A scope whose tests read that way keeps its tags
by hand, and its comment in `scripts/check-paths.toml` should say so.

The rule itself is `guard.tag_violations`, which takes plain data: a test's id, its tags and the files it read.
Another runner, such as vitest, follows the same contract with its own adapter that collects that data.
