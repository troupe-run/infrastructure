"""openspec-scope-and-test-deadlines task 2.1: a Hypothesis test that starts processes can't use the
default deadline (spec: quality-gates; design D4; #545)."""

import os
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent

# The default profile, wherever this runs: Hypothesis loads its `ci` profile, which has no deadline,
# when CI is set, and the check is about the default one.
CONFTEST = f"""\
import sys
sys.path.insert(0, {str(TESTS)!r})
from hypothesis import settings
settings.load_profile("default")
from subprocess_deadline import pytest_runtest_call  # noqa: F401
"""

HEADER = """\
import subprocess
from hypothesis import given, settings, strategies as st
from subprocess_deadline import SUBPROCESS_DEADLINE
"""


def run(tmp_path: Path, test: str) -> subprocess.CompletedProcess[str]:
    """Run one test file in a project of its own, without this repository's settings and plugins."""
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (tmp_path / "conftest.py").write_text(CONFTEST, encoding="utf-8")
    (tmp_path / "test_it.py").write_text(HEADER + test, encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST_")}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_it.py"],
        cwd=tmp_path, capture_output=True, text=True, env=env, check=False,
    )  # fmt: skip


def test_a_hypothesis_test_starting_git_on_the_default_deadline_fails(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        "@settings(max_examples=3)\n"
        "@given(st.integers())\n"
        "def test_runs_git(n):\n"
        '    subprocess.run(["git", "--version"], capture_output=True, check=True)\n',
    )
    assert result.returncode == 1, result.stdout
    assert "test_it.py::test_runs_git started " in result.stdout
    assert "subprocesses on Hypothesis's default deadline" in result.stdout
    assert "@settings(deadline=SUBPROCESS_DEADLINE)" in result.stdout


def test_one_on_the_measured_deadline_passes(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        "@settings(max_examples=3, deadline=SUBPROCESS_DEADLINE)\n"
        "@given(st.integers())\n"
        "def test_runs_git(n):\n"
        '    subprocess.run(["git", "--version"], capture_output=True, check=True)\n',
    )
    assert result.returncode == 0, result.stdout


def test_one_starting_no_process_on_the_default_deadline_passes(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        "@given(st.integers())\ndef test_adds(n):\n    assert n + 0 == n\n",
    )
    assert result.returncode == 0, result.stdout


def test_a_test_without_hypothesis_may_start_processes(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        "def test_runs_git():\n"
        '    subprocess.run(["git", "--version"], capture_output=True, check=True)\n',
    )
    assert result.returncode == 0, result.stdout
