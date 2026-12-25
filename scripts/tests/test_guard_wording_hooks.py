"""The delivered-wording rule in the commit hook and the guard's GitHub check: it refuses, and
with WORDING_REFUSES False it warns and lets the commit or check pass (spec: guard-delivery;
delivered-wording design D5, D6; delivered-wording-refuses design D1, D2)."""

import json
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import Repo, git

import guard
import guard_wording

SCRIPT = "scripts/runner_capacity.py"
DELIVERED = [SCRIPT, "scripts/guard.py", guard.DELIVERY_LIST]
SOURCE = (
    "def next_step(leg):\n"
    '    return f"the merge queue drops this entry, and auto-merge re-queues #{leg}"\n'
)
COPYING = 'def test_merge_group(out):\n    assert "the merge queue drops this entry" in out\n'
BUILT = (
    "import runner_capacity\n\n\n"
    "def test_merge_group(out):\n"
    "    assert runner_capacity.next_step(608) in out\n"
)
TEST = "scripts/tests/test_capacity.py"


def receiving(repo: Repo) -> None:
    """A repository that receives the guard, with the delivered script committed."""
    repo.write(SCRIPT, SOURCE)
    listing = {"source": guard.SOURCE_REPOSITORY, "files": DELIVERED}
    repo.write(guard.DELIVERY_LIST, json.dumps(listing))
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "chore(guard): deliver")
    repo.change("add-thing")
    repo.switch("add-thing")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "docs(openspec): plan add-thing")


def warning_only(repo: Repo) -> None:
    """The repository's copy of the guard with the rule turned back to warning."""
    path = "scripts/guard_wording.py"
    text = (repo.path / path).read_text(encoding="utf-8")
    assert "\nWORDING_REFUSES = True\n" in text
    repo.write(path, text.replace("\nWORDING_REFUSES = True\n", "\nWORDING_REFUSES = False\n"))
    git(repo.path, "add", path)
    git(repo.path, "commit", "-q", "--no-verify", "-m", "chore(guard): warn only")


def test_a_staged_copying_test_is_refused_under_delivered_wording(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.hooks_on()
    receiving(repo)
    before = repo.head()
    repo.write(TEST, COPYING)
    result = repo.commit("test(capacity): check the merge group")
    assert result.returncode != 0
    assert repo.head() == before
    assert f"guard: delivered-wording: {TEST}:2 copies" in result.stderr
    assert "(warning)" not in result.stderr
    assert "`from runner_capacity import next_step`" in result.stderr


def test_with_the_switch_off_a_staged_copying_test_is_committed_with_the_warning(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.hooks_on()
    warning_only(repo)
    receiving(repo)
    before = repo.head()
    repo.write(TEST, COPYING)
    result = repo.commit("test(capacity): check the merge group")
    assert result.returncode == 0, result.stderr
    assert repo.head() != before
    assert f"guard: delivered-wording (warning): {TEST}:2 copies" in result.stderr
    assert f"from {SCRIPT} (next_step)" in result.stderr
    assert "`from runner_capacity import next_step`" in result.stderr


def test_a_staged_test_that_builds_the_text_is_committed_without_a_warning(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.hooks_on()
    receiving(repo)
    repo.write(TEST, BUILT)
    result = repo.commit("test(capacity): check the merge group")
    assert result.returncode == 0, result.stderr
    assert "delivered-wording" not in result.stderr


def test_a_commit_with_no_test_file_reads_no_delivered_file(tmp_path: Path) -> None:
    read: list[str] = []

    def reader(path: str) -> str | None:
        read.append(path)
        return SOURCE

    decision = guard.wording_in_commit(
        tmp_path, ["scripts/check.py", "docs/a.md"], reader, frozenset(DELIVERED)
    )
    assert not decision.refused
    assert read == []


def test_with_the_switch_off_the_check_warns_on_a_copying_test_and_passes(
    make_repo: Callable[[], Repo],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(guard_wording, "WORDING_REFUSES", False)
    repo = make_repo()
    receiving(repo)
    base = repo.head()
    repo.write(TEST, COPYING)
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "test(capacity): check the merge group")
    assert guard.run_ci(repo.path, base, repo.head(), "add-thing") == []
    out = capsys.readouterr().out
    assert out.startswith(f"::warning::guard: delivered-wording (warning): {TEST}:2 copies")
    assert "%0A  fix: Build the expected text" in out
    assert out.count("\n") == 1


def test_the_check_fails_under_delivered_wording_on_a_copying_test(
    make_repo: Callable[[], Repo], capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo()
    receiving(repo)
    base = repo.head()
    repo.write(TEST, COPYING)
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "test(capacity): check the merge group")
    [refusal] = guard.run_ci(repo.path, base, repo.head(), "add-thing")
    assert refusal.rule == "delivered-wording"
    assert f"{TEST}:2 copies" in refusal.problem
    assert "::warning::" not in capsys.readouterr().out


def test_the_source_repository_gets_no_warning(
    make_repo: Callable[[], Repo], capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo()
    repo.write(SCRIPT, SOURCE)
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "feat: the script")
    repo.change("add-thing")
    repo.switch("add-thing")
    base = repo.head()
    repo.write(TEST, COPYING)
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "test(capacity): pin the wording")
    assert guard.run_ci(repo.path, base, repo.head(), "add-thing") == []
    assert "delivered-wording" not in capsys.readouterr().out
