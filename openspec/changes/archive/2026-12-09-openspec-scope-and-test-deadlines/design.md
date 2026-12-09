# Design

## Context

`scripts/check-paths.toml` tells the commit guard what a commit's staged paths need from `scripts/check.py`: nothing
(`[skip]`), the gates with the tests narrowed to a scope's tags (`[scopes.<name>]`), or the full check. A scope runs
every gate; when no test carries its tag, pytest selects nothing and `check.py` says there was nothing to test.

The size gate (`scripts/quality_gates.py size`) measures every file a change adds or changes, except what
`quality-gates.toml`'s `[size] exclude` matches: `**/fixtures/**`, `openspec/changes/archive/**`, `uv.lock` and the
state. So it measures `openspec/specs/**`, `openspec/config.yaml` and the active changes, all of which `[skip]` covers
today.

For #545, measured on 2026-12-09 with `judge_force_push` on the issue's falsifying example
(`git push --tags --force-if-includes --tags --force-if-includes`) in a worker repository like the test's:

| 1-minute load | examples | median | slowest |
|---|---|---|---|
| ~31 | 20 | 38 ms | 56 ms |
| ~68 | 400 | 51 ms | 118 ms |

Each forcing example runs four `git` commands: `remote get-url origin`, `rev-parse --abbrev-ref HEAD`,
`symbolic-ref --quiet --short refs/remotes/origin/HEAD` and `rev-parse --verify --quiet refs/remotes/origin/<branch>^{commit}`.
Each answers a different question the rule needs (which repository, which branch, the default branch, the fetched
tip). The issue's failure was 370 ms on the first call and 53 ms on Hypothesis's re-run, at a load of about 17: a
scheduling stall, not work the guard repeats.

Of the 38 Hypothesis tests in `scripts/tests/`, a run with an audit hook on `subprocess.Popen` found two that start
subprocesses: the force-push test (446 starts, default deadline) and
`test_composed_nestings_are_read_as_bash_runs_them_or_refused_as_unreadable` (99 starts, `deadline=None`).

## Goals / Non-Goals

**Goals:** a commit that stages only OpenSpec files runs the size gate locally; the force-push property test can't fail
on timing alone; a new subprocess-running property test can't silently take the default deadline.

**Non-Goals:** changing `scripts/guard.py` or `scripts/guard_pytest.py` (delivered files); changing troupe's or
website's declarations, which have the same skip (raised separately); fewer `git` calls in the guard.

## Decisions

### D1. `openspec/**` becomes a scope with no tests, and `[skip]` goes

A scope runs every gate and narrows the tests to its tag, and no test is tagged `openspec`, so a commit of OpenSpec
files runs the gates and no tests. The skip can't be kept for `openspec/changes/archive/**` alone: an entry is an exact
path or `dir/**`, a path can't be both skipped and in a scope, and the active changes, which are measured, sit beside
`archive/` under `openspec/changes/`, so no scope entry could cover them without overlapping it. Archive commits stage
the moved change and the synced spec together, so they'd run the gates anyway.

Alternative: leave `openspec/**` in no group, so it runs the full check. Rejected: the tests don't read these files
(guard_pytest's tag check still enforces that, now as "tag it `openspec`"), so the full test run would buy nothing.

The guarantee guard_pytest gave for the skip carries over: a test that reads a file under `openspec/` now fails unless
it's tagged `openspec`, instead of failing outright.

### D2. The pinning test works from the tracked files

The test lists tracked files (`git ls-files`), keeps those the size gate would measure (not matched by `[size] exclude`,
using `quality_gates.excluded`, and not binary), and asserts none is matched by a `[skip]` entry, naming each one that
is. It reads the real `scripts/check-paths.toml` and `quality-gates.toml`, so it fails on today's declaration (every
main spec is in `[skip]`) and on any later skip entry that covers a measured file. Neither file is in a scope, so the
test needs no tag.

### D3. One measured deadline, `SUBPROCESS_DEADLINE`, of 2 seconds

`scripts/tests/subprocess_deadline.py` holds `SUBPROCESS_DEADLINE = timedelta(seconds=2)`, with a docstring giving the measurements
above and the reason: an example that starts processes is bounded by process start-up on a shared machine, not by its
own work. Two seconds is over five times the slowest example yet seen (370 ms) and about forty times the median at a
load of 68, yet still fails an example that hangs, retries or reaches the network. The force-push test imports and uses
it. The nested-commands test keeps `deadline=None`, which the issue accepts and which it already had for its own
reasons; changing a passing test's deadline isn't needed here.

Alternative: `deadline=None` on the force-push test. Rejected: the owner asked for a deadline that fits, not none.

### D4. conftest fails a subprocess on the default deadline

`scripts/tests/subprocess_deadline.py` installs an audit hook on the `subprocess.Popen` event, which counts starts
only while a test's call phase is running in this process. A `pytest_runtest_call` hook wrapper reads the test's
Hypothesis settings (`is_hypothesis_test`, and the settings Hypothesis attached to the function); when the deadline is
the default profile's and at least one subprocess started, it fails the test with a message naming
`SUBPROCESS_DEADLINE`. `scripts/tests/conftest.py` imports the hook, so every run has it. It's a module of its own so a
throwaway pytest project can load it without the rest of conftest, and it's this repository's own, not in
`guard_pytest`, so nothing is delivered. Its tests run small Hypothesis tests in such a project: one that starts `git`
on the default deadline fails, one with the named deadline passes, one that starts nothing passes, and a test without
Hypothesis may start processes.

## Risks / Trade-offs

- **OpenSpec commits take longer** (ruff, mypy, the diff gates, tofu fmt/validate, tflint). Measured in task 1.4; it's
  the cost of catching the size failure before CI, which is what #547 asks.
- **A test whose examples start a process only sometimes** is caught only on runs that do. The message names the fix,
  so a later run that hits it is a one-line change.
- **CI has no deadline at all.** Where `CI` is set, Hypothesis loads its `ci` profile, whose deadline is `None`, so
  the check passes everything there and the timing failure can only happen locally, the commit guard's check
  included. Found when CI's `check` leg failed the check's own test on #548; that test now loads the `default`
  profile in its throwaway project.

## Migration Plan

None beyond merging. No delivered file changes, so no target in `guard_targets` is affected. `plan_needed.py` plans the
pull request because `scripts/check-paths.toml` isn't on its never-read list; the plan should show no changes.
