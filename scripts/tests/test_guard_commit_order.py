"""The commit hooks refuse for cheap reasons before scripts/check.py runs, never after (#591;
cheap-rules-and-comment-scope design D1). Real commits in a temporary repository, with a check that
records each run in the git directory, outside the work being committed."""

from collections.abc import Callable

from conftest import Repo, git

RECORDING_CHECK = (
    "from pathlib import Path\n"
    'with Path(".git/check-ran").open("a", encoding="utf-8") as record:\n'
    '    record.write("ran\\n")\n'
    'print("check: all gates passed")\n'
)
SCHEMA = "protocol/schemas/a.schema.json"


def recording_repo(make_repo: Callable[[], Repo]) -> Repo:
    """Hooks on, a recording check, a protocol schema, a tracked `a.txt` and a change branch."""
    repo = make_repo()
    repo.write(SCHEMA, '{"type": "object"}\n')
    repo.write("a.txt", "a\n")
    repo.write("b.txt", "b\n")
    repo.hooks_on(check_script=RECORDING_CHECK)
    repo.change("add-thing")
    repo.switch("add-thing")
    assert repo.commit("docs(openspec): propose add-thing").returncode == 0
    (repo.path / ".git/check-ran").unlink()
    return repo


def check_runs(repo: Repo) -> int:
    record = repo.path / ".git/check-ran"
    return len(record.read_text(encoding="utf-8").splitlines()) if record.exists() else 0


def test_a_schema_change_under_a_type_that_releases_nothing_is_refused_without_the_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo = recording_repo(make_repo)
    before = repo.head()
    repo.write(SCHEMA, '{"type": "object", "description": "A."}\n')
    result = repo.commit("docs(protocol): describe the schema")
    assert result.returncode != 0
    assert "guard: schema-commit-type:" in result.stderr
    assert "scripts/check.py" not in result.stderr
    assert check_runs(repo) == 0
    assert repo.head() == before


def test_a_non_conventional_message_is_refused_without_the_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo = recording_repo(make_repo)
    repo.write("a.txt", "a, changed\n")
    result = repo.commit("fixed stuff")
    assert result.returncode != 0
    assert "guard: commit-message:" in result.stderr
    assert check_runs(repo) == 0


def test_partial_staging_is_refused_without_the_check(make_repo: Callable[[], Repo]) -> None:
    repo = recording_repo(make_repo)
    repo.write("a.txt", "a, changed\n")
    repo.write("b.txt", "b, changed\n")
    result = repo.commit("fix: change a", "a.txt")
    assert result.returncode != 0
    assert "guard: commit-checks: tracked files have unstaged changes (b.txt)" in result.stderr
    assert check_runs(repo) == 0


def test_a_commit_meeting_every_cheap_rule_runs_the_check_once(
    make_repo: Callable[[], Repo],
) -> None:
    repo = recording_repo(make_repo)
    before = repo.head()
    repo.write("a.txt", "a, changed\n")
    result = repo.commit("fix: change a")
    assert result.returncode == 0, result.stderr
    assert check_runs(repo) == 1
    assert repo.head() != before


def test_a_merge_commit_runs_the_check(make_repo: Callable[[], Repo]) -> None:
    """`git merge` runs commit-msg but not pre-commit, so the check must be in commit-msg."""
    repo = recording_repo(make_repo)
    git(repo.path, "switch", "-q", "-c", "side", "main")
    repo.write("b.txt", "b, on side\n")
    git(repo.path, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-am", "fix: change b")
    git(repo.path, "switch", "-q", "add-thing")
    (repo.path / ".git/check-ran").unlink(missing_ok=True)
    merge = ("merge", "-q", "--no-ff", "-m", "chore: merge side", "side")
    result = git(repo.path, *merge, check=False)
    assert result.returncode == 0, result.stderr
    assert check_runs(repo) == 1
