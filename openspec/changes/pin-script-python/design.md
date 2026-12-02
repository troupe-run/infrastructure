# Design: pin-script-python

## Context

The owner's decision on #455 (2026-12-02): pin every place the delivered scripts run to the supported Python (3.14
today), from one source, and drop 3.12. Today the scripts run on three kinds of interpreter:

- **The runner's own `python3`** (Ubuntu 24.04's 3.12): `python3 scripts/...` in `ci.yml` (queue_passed,
  guard_tests_needed), `tofu.yml` (plan_needed, plan_target, main_ci), `mutation.yml` and `mutation-pr.yml` (the
  peaks summary, the npm branch's run, the state harvest and merge, the report's comment), and 15 inline steps in
  `claude-review.yml` with `shell: python3 {0}`.
- **Whatever uv finds**: the git hooks, the Claude Code hooks and `guard.yml` run
  `uv run --no-project python scripts/guard.py`, which takes the first interpreter uv discovers.
- **setup-uv's pin**: `python-version: "3.12"` in `tofu.yml`, `schedules.yml`, `auto-merge.yml`,
  `dependabot-issues.yml` and `mutation.yml`'s issues job; `"3.15"` in `ci.yml`'s check job, `mutation-pr.yml`,
  `mutation.yml` and `dependency-report.yml`.

Nothing holds these together, so the guard's tests had to cover 3.12 to 3.15.

## Goals / Non-Goals

**Goals:** one declared version; every script and inline step runs on it or, for steps in a project environment, on
a version in the supported pair; the check fails when any pin drifts; guard-tests on 3.14 and 3.15 only.

**Non-goals:** changing which Python a repository's own tests run on (the `check` job's 3.15 coverage leg, the
mutation runs' project environment); troupe's and website's own workflows (follow-ups, listed in the proposal);
changing what any script does.

## Decisions

### D1: The source is this repository's `requires-python` lower bound

`pyproject.toml`'s `requires-python = ">=3.14"` is the supported Python. It is already where a Python project says
what it runs on, ruff and mypy read their targets next to it, and uv honours it for this repository's own
environment.

Alternatives considered:
- *Read troupe's bound.* The owner's decision names troupe's lower bound as what the pin follows, but this
  repository's check runs offline and hermetically; reading another repository at check time would make every check
  depend on GitHub. Instead troupe's agreement check reads the pin delivered here (D7), so the two are still held
  together, by the repository that owns the range.
- *A new constant file.* One more place to look, and `requires-python` would still need to agree with it.

### D2: Every `uv run --no-project` names `--python` explicitly

setup-uv's `python-version` input exports `UV_PYTHON` to the job, so a job that sets it would already pin uv's
choice. But that pin is invisible at the step, disappears when someone copies the step to another job, and doesn't
exist in hooks. So every `uv run --no-project` in a workflow, hook or `settings.json` carries
`--python <supported>`, which overrides `UV_PYTHON`; one regular expression finds them all, and the check needs no
model of jobs. setup-uv's `python-version` stays where a job installs the project (`uv sync`), and must name a
version of the supported pair (D5).

Steps that run in the project's environment (`uv run scripts/check.py`, `uv run --no-sync python
scripts/mutation_pr.py`) aren't changed: they run on the project's interpreter, set by setup-uv, which is one of the
pair.

### D3: Inline Python uses uv as its shell

GitHub accepts any command as a step's `shell` if it contains `{0}`, the path of the step's script. The 15 inline
steps in `claude-review.yml` become `shell: uv run --no-config --no-project --python 3.14 python {0}`, and each job
that has one (`gate`, `plan`, the session and follow-up jobs, `resolve`, `completed`) sets up uv as its first step. The steps use only the standard library, so `--no-project` needs no install. setup-uv
adds a few seconds a job; uv downloads 3.14 if the runner's tool cache lacks it, which the cache step of setup-uv
keeps quick.

A step that ran `python3 scripts/x.py` in a job without uv (`ci.yml`'s `changes` on a push, `guard-tests-result`,
`tofu.yml`'s plan-needed, target and main-CI steps, `mutation-pr.yml`'s `comment`, `mutation.yml`'s harvest and merge
jobs) gets a setup-uv step first, without `python-version`, since the step names its own.

`run_contained` (the mutation runs' containment) restores the step's exported environment inside, so
`run_contained uv run --no-config --no-project --python 3.14 scripts/mutation_pr.py ...` finds uv on `PATH` as the
`python3` call did.

### D3a: A workflow's uv reads nothing from the checkout

`python3 {0}` read nothing from the working directory. uv does: `--no-project` skips `pyproject.toml` and
`.python-version`, but uv still discovers a `uv.toml` in the working directory and its parents, where a pull request
could set `python-install-mirror`, an index or `python-preference` for steps that hold the review App's tokens (the
`resolve` job's can write contents). So every `uv run --no-project` in a workflow also passes `--no-config`, and
`scripts/python_pin.py` requires it there. In `claude-review.yml` uv is set up before anything is checked out, so
setup-uv's own reading of a `pyproject.toml` or `uv.toml` (for a `required-version`) finds nothing from the pull
request. The hooks keep reading uv's configuration: they run on the contributor's machine, whose uv settings (a
mirror behind a firewall, say) are theirs (found by Claude's review of ece7994).

### D4: The hooks pin too, and fail rather than fall back

`.githooks/*` and `.claude/settings.json` run `uv run --quiet --no-project --python 3.14 python ...`. Where uv can't
find or download 3.14, the hook fails with uv's own error, which names the version. A hook that fell back to another
interpreter would run the guard on a version nobody tests, which is what this change removes (and a fallback would
be a malformed-input-as-default). Anyone developing troupe already needs 3.14; the README's setup and
`docs/development-workflow.md` say so.

### D5: The check: `scripts/python_pin.py` and its test

A standard-library module, `scripts/python_pin.py`, with `problems(root) -> list[str]`, and a test that asserts
`problems(ROOT) == []`, plus a test per rule on a temporary tree. Each problem names the file, the line, what it says
and what it needs. It checks:

1. `requires-python` is `>=3.X` (any other form is a problem, not a guess); ruff's `target-version` is `py3X`;
   mypy's `python_version` is `3.X`.
2. In every workflow, hook and `.claude/settings.json`: each `--python <v>` names `3.X`, and each
   `uv run ... --no-project` names `--python`; in a workflow, it names `--no-config` too (D3a).
3. No workflow line runs bare `python3` (as a command or a `shell:`), so nothing runs the runner's interpreter.
4. `ci.yml`'s guard-tests matrix is exactly two versions, `3.X` and `3.(X+1)` (troupe's "current − 1" window), and
   every setup-uv `python-version` literal in a workflow is one of them (a `${{ matrix.python }}` expression is the
   matrix's own).

It reads text with regular expressions rather than parsing YAML, so the line numbers are exact and the module stays
standard library like the guard. Its test reads workflows and hooks, which no check-paths scope names, so it runs on
the full check, as every workflow change does already.

### D6: guard-tests matrix and comment

`python: ["3.14", "3.15"]`, with Linux 3.15 still excluded because the `check` job covers it (coverage leg). The
comment says the guard's tests run on "every Python version troupe supports, as troupe's contributing/releasing.md
('Supported Python versions') decides, the lowest being this repository's requires-python (spec: python-pin)", and
no version numbers. `test_ci_workflow.py`'s "Linux 3.12 is tested" becomes "Linux runs the supported Python".

### D7: Across repositories: infrastructure moves first

troupe's agreement check (`scripts/python_versions.py`, troupe's follow-up) will require the pin in the delivered
files to be one of troupe's supported versions, and drop `OLD_TARGET`, `_RUNNER_PYTHON` and the py312 per-file list.
"One of", not "the lowest": each October troupe adds the new release and drops the oldest in one change. If this
repository moves first, to troupe's current highest (which stays supported after the move), troupe's check passes
throughout; then troupe moves. If the pin had to equal troupe's lowest, one of the two repositories' `main` would
fail between the two merges.

## Risks / Trade-offs

- **Offline contributors without 3.14** can't commit until uv has 3.14 (D4). Accepted: it's troupe's own minimum.
- **A runner's tool cache without 3.14** makes uv download it (~20 MB) in each job that pins it. Accepted; setup-uv
  caches uv's data where `enable-cache` is set.
- **Ubuntu's `python3` stays usable by any new step** someone writes; the check (D5.3) is what stops it.
- **The plan delivers six files to troupe and five to website** (hooks, settings, `guard.yml`, `claude-review.yml`,
  and to troupe `mutation-pr.yml` and the docstring-only changes of the mutation scripts): the owner approves it like
  any delivery.

## Migration Plan

One pull request here; the owner approves its plan and the apply delivers the files. **The apply waits for
troupe#602's first part to be on troupe's `main`**: with the py314 target, `ruff format` here rewrites
`except (A, B):` as `except A, B:` (PEP 758, 3.14 only) in delivered files such as `guard.py` and
`mutation_state.py`, and troupe still lints the delivered files with a per-file `py312` target, so the delivery would
turn troupe's `main` red. troupe#602 first stops linting the delivered files under that target (they're linted at their
source, here). The rest of troupe's and website's follow-ups (proposal, Impact) land in any order.
