"""Decide whether a pull request needs the guard's tests on every OS and Python, from its paths.

Usage (in .github/workflows/ci.yml's `changes` job; the changed paths on stdin, one per line, as
scripts/ci_paths.py lists them, though any list of paths works):
    uv run --no-config --no-project --python 3.15 scripts/guard_tests_needed.py \
        < "$RUNNER_TEMP/paths"

Prints `guard=true` or `guard=false`, for $GITHUB_OUTPUT. Spec: ci-checks; run-checks-by-path
design D5.

And in the `guard tests` job, which stands in for the legs as the required check (design D6):
    uv run --no-config --no-project --python 3.15 scripts/guard_tests_needed.py \
        --result "$LEGS" "$CHANGES" "$GUARD"

where LEGS and CHANGES are the jobs' results and GUARD the `changes` job's answer. It exits 0 when
the legs passed, or were skipped because `changes` said they weren't needed, and 1 otherwise.

The list below names what the guard's tests depend on, the opposite of plan_needed.py's list. A
path missing here costs only the other OSes on one pull request: whenever any of these changes, the
`check` job runs the full check, every guard test among it, on Linux, and main runs every leg
after the merge. A test fails if a file the guard delivers isn't covered. An empty list needs them.

Standard library only: the job runs it without installing the project, on the
supported Python (spec: python-pin).
"""

import sys
from collections.abc import Iterable, Sequence

# Beside this script, so first on the import path when it runs: what each result means.
import runner_capacity

# Directories (ending in /), file-name prefixes (ending in _) and files the guard's tests depend on.
DEPENDS_ON = (
    # The guard's files, delivered to every governed repository (tofu/guard_delivery.tf).
    "scripts/guard.py",
    # The modules guard.py imports (GUARD_MODULES in scripts/guard_facts.py).
    "scripts/guard_facts.py",
    "scripts/guard_commits.py",
    "scripts/guard_shell.py",
    "scripts/guard_gh_words.py",
    "scripts/guard_pr.py",
    "scripts/guard_gh.py",
    "scripts/guard_push.py",
    "scripts/guard_claude.py",
    "scripts/guard_range.py",
    "scripts/guard_github.py",
    "scripts/guard_wording.py",
    "scripts/guard_pytest.py",
    ".githooks/",
    ".claude/settings.json",
    # Each target's own .claude/settings.json, what its delivery holds (spec: claude-plugins).
    "tofu/claude-settings/",
    ".github/workflows/guard.yml",
    # Delivered with the guard, so a change to it runs every leg before it's delivered (spec:
    # pr-review), though the guard's tests don't read it.
    ".github/workflows/claude-review.yml",
    # The same, for the dispatcher that starts dependabot-issues (spec: dependency-updates).
    ".github/workflows/dependabot-dispatch.yml",
    # The same, for the relay that brings it a `hold` label change (spec: dependency-updates).
    ".github/workflows/hold-label.yml",
    # The same, for the runner-capacity re-run and the script aggregates call (spec:
    # runner-capacity).
    ".github/workflows/rerun-capacity.yml",
    "scripts/runner_capacity.py",
    # Its hourly sweep (pace-capacity-retries design D2).
    "scripts/runner_capacity_sweep.py",
    # The same, for the script that picks the paths CI scopes by (spec: ci-paths).
    "scripts/ci_paths.py",
    # The merge gates' measures, delivered too and run in troupe's check on every OS (spec:
    # quality-gates), and the real tool output its tests read.
    "scripts/quality_gates.py",
    "scripts/quality_audit.py",
    "scripts/tests/fixtures/quality-gates/",
    "scripts/tests/quality_gates_support.py",
    # The same, for the pull request mutation report and what it runs (spec: mutation-testing).
    ".github/workflows/mutation-pr.yml",
    "scripts/mutation.json",
    "scripts/mutation_children.py",
    "scripts/mutation_pr.py",
    "scripts/mutation_report.py",
    "scripts/mutation_run.py",
    "scripts/mutation_settings.py",
    "scripts/mutation_show.py",
    "scripts/mutation_state.py",
    # OpenSpec's skills, delivered too, and the links skill-links checks for them (spec:
    # guard-delivery; openspec-2-4-1 design D7, D9).
    ".agents/skills/",
    ".claude/skills/",
    # Its tests, what they share, and what they run with.
    "scripts/tests/test_guard_",
    "scripts/tests/conftest.py",
    "scripts/check-paths.toml",
    "pyproject.toml",
    "uv.lock",
    # The matrix itself.
    ".github/workflows/ci.yml",
)


def depends_on(path: str) -> bool:
    return any(
        path.startswith(entry) if entry.endswith(("/", "_")) else path == entry
        for entry in DEPENDS_ON
    )


def guard_tests_needed(paths: Iterable[str]) -> bool:
    changed = [path.strip() for path in paths if path.strip()]
    return not changed or any(depends_on(path) for path in changed)


def result_problem(legs: str, changes: str, guard: str) -> str | None:
    """Why the legs' result fails the `guard tests` check, or None when it passes. Any result not
    named here fails, so a skip nobody asked for can't pass as one that was; runner_capacity says
    why (know-abandoned-legs design D2)."""
    if legs == "success":
        return None
    if legs == "skipped" and changes == "success" and guard == "false":
        return None
    if legs == "skipped":
        return (
            f"the legs were skipped, but `changes` was {changes or 'not run'} and answered "
            f"guard={guard or '(nothing)'}, so nothing said they weren't needed"
        )
    return runner_capacity.result_problem("the legs'", legs)


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    if args[:1] == ["--result"]:
        if len(args) != 4:
            print("usage: guard_tests_needed.py --result LEGS CHANGES GUARD", file=sys.stderr)
            return 2
        problem = result_problem(*args[1:])
        if problem is not None:
            print(f"guard tests: {problem}.", file=sys.stderr)
            return 1
        print("guard tests: passed", flush=True)
        return 0
    print(f"guard={'true' if guard_tests_needed(sys.stdin) else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
