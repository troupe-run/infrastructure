"""archive-in-last-commit tasks 2.1-2.2: which diff a pull request's CI scopes by (spec: ci-paths,
"A ready pull request's OpenSpec-only push runs only what that push changed"; design D4)."""

import io
from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from conftest import Repo, git

import ci_paths

REPOSITORY = "troupe-run/example"


@dataclass
class FakeGh:
    """GitHub's answers: the successful pull_request runs of CI on each head, and each run's jobs.
    `fail` makes every read fail, as a timeout or an outage would."""

    runs: dict[str, list[int]] = field(default_factory=dict)
    jobs: dict[int, list[dict[str, str]]] = field(default_factory=dict)
    fail: bool = False
    calls: list[list[str]] = field(default_factory=list)

    def __call__(self, args: list[str]) -> Any:  # noqa: ANN401 (JSON)
        self.calls.append(args)
        if self.fail:
            raise ci_paths.ReadError("gh: request timed out")
        path = args[1]
        if "/actions/workflows/ci.yml/runs?" in path:
            sha = path.split("head_sha=")[1].split("&")[0]
            return {"workflow_runs": [{"id": n} for n in self.runs.get(sha, [])]}
        if "/actions/runs/" in path:
            run = int(path.split("/actions/runs/")[1].split("/")[0])
            return {"jobs": self.jobs.get(run, [])}
        raise AssertionError(f"unexpected gh call {args}")


def passed(gh: FakeGh, sha: str, check: str = "success") -> FakeGh:
    run = len(gh.jobs) + 1
    gh.runs.setdefault(sha, []).append(run)
    gh.jobs[run] = [
        {"name": "changes", "conclusion": "success"},
        {"name": "check", "conclusion": check},
    ]
    return gh


@dataclass
class PullRequest:
    repo: Repo
    base: str
    before: str
    head: str = ""


def pull_request(make_repo: Callable[[], Repo]) -> PullRequest:
    """main, and a branch with one code commit and an active change: the head CI last saw."""
    repo = make_repo()
    repo.write("src.py", "x = 1\n")
    repo.change("add-thing", tasks="- [ ] 1.1 build it\n")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "-m", "chore: set up")
    base = repo.head()
    repo.switch("add-thing")
    repo.write("src.py", "x = 2\n")
    repo.change("add-thing", tasks="- [x] 1.1 build it\n")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "-m", "fix: change x")
    return PullRequest(repo, base, repo.head())


def amend_archive(pr: PullRequest) -> PullRequest:
    """The change archived and a spec synced, amended into the last commit."""
    root = pr.repo.path
    (root / "openspec/changes/archive").mkdir(parents=True)
    git(root, "mv", "openspec/changes/add-thing", "openspec/changes/archive/2026-12-16-add-thing")
    pr.repo.write("openspec/specs/thing/spec.md", "# thing\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--amend", "--no-edit")
    pr.head = pr.repo.head()
    return pr


def whole(pr: PullRequest) -> list[str]:
    out = git(pr.repo.path, "diff", "--name-only", "--no-renames", f"{pr.base}...{pr.head}")
    return out.stdout.splitlines()


def decide(pr: PullRequest, gh: FakeGh, action: str = "synchronize") -> ci_paths.Answer:
    return ci_paths.decide(
        gh,
        root=pr.repo.path,
        repository=REPOSITORY,
        workflow="ci.yml",
        job="check",
        action=action,
        base=pr.base,
        head=pr.head,
        before=pr.before,
    )


def test_an_archive_amended_onto_a_head_that_passed_scopes_by_the_archive_alone(
    make_repo: Callable[[], Repo],
) -> None:
    pr = amend_archive(pull_request(make_repo))
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == [
        "openspec/changes/add-thing/tasks.md",
        "openspec/changes/archive/2026-12-16-add-thing/tasks.md",
        "openspec/specs/thing/spec.md",
    ]
    assert answer.since_before
    assert "src.py" in whole(pr)


def test_a_push_that_also_changes_code_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo],
) -> None:
    pr = pull_request(make_repo)
    pr.repo.write("src.py", "x = 3\n")
    amend_archive(pr)
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == whole(pr)
    assert not answer.since_before
    assert "outside openspec/" in answer.why


def test_a_push_that_also_rebases_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo],
) -> None:
    pr = pull_request(make_repo)
    root = pr.repo.path
    # main moves by an OpenSpec-only commit, so only the merge base tells the rebase apart.
    git(root, "switch", "-q", "main")
    pr.repo.write("openspec/specs/other/spec.md", "# other\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "docs: other")
    pr.base = pr.repo.head()
    git(root, "switch", "-q", "add-thing")
    git(root, "rebase", "-q", "main")
    amend_archive(pr)
    assert all(
        p.startswith("openspec/")
        for p in git(root, "diff", "--name-only", pr.before, pr.head).stdout.split()
    )
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == whole(pr)
    assert "merge base" in answer.why


@pytest.mark.parametrize(
    "gh",
    [
        FakeGh(),
        passed(FakeGh(), "0" * 40),
    ],
    ids=["no passing run on the previous head", "a passing run on another head only"],
)
def test_a_previous_head_ci_didn_t_pass_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo], gh: FakeGh
) -> None:
    pr = amend_archive(pull_request(make_repo))
    answer = decide(pr, gh)
    assert answer.paths == whole(pr)
    assert "passed" in answer.why


def test_a_draft_s_run_with_its_check_skipped_doesn_t_count(
    make_repo: Callable[[], Repo],
) -> None:
    pr = amend_archive(pull_request(make_repo))
    answer = decide(pr, passed(FakeGh(), pr.before, check="skipped"))
    assert answer.paths == whole(pr)


@pytest.mark.parametrize("action", ["opened", "reopened", "ready_for_review", ""])
def test_marking_ready_opening_or_reopening_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo], action: str
) -> None:
    pr = amend_archive(pull_request(make_repo))
    gh = passed(FakeGh(), pr.before)
    answer = decide(pr, gh, action=action)
    assert answer.paths == whole(pr)
    assert gh.calls == []


def test_an_unreachable_previous_head_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo],
) -> None:
    pr = amend_archive(pull_request(make_repo))
    pr.before = "f" * 40
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == whole(pr)
    assert "isn't in the checkout" in answer.why


def test_a_failed_read_of_github_scopes_by_the_whole_pull_request_with_a_warning(
    make_repo: Callable[[], Repo],
) -> None:
    pr = amend_archive(pull_request(make_repo))
    answer = decide(pr, FakeGh(fail=True))
    assert answer.paths == whole(pr)
    assert answer.warning
    assert "timed out" in answer.why


def test_an_empty_push_scopes_by_the_whole_pull_request(make_repo: Callable[[], Repo]) -> None:
    pr = pull_request(make_repo)
    pr.head = pr.before
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == whole(pr)


def test_a_file_moved_into_openspec_scopes_by_the_whole_pull_request(
    make_repo: Callable[[], Repo],
) -> None:
    pr = pull_request(make_repo)
    git(pr.repo.path, "mv", "src.py", "openspec/src.py")
    git(pr.repo.path, "commit", "-q", "--amend", "--no-edit")
    pr.head = pr.repo.head()
    answer = decide(pr, passed(FakeGh(), pr.before))
    assert answer.paths == whole(pr)
    assert "src.py" in answer.paths


def run_main(pr: PullRequest, gh: FakeGh, monkeypatch: pytest.MonkeyPatch) -> tuple[int, str, str]:
    monkeypatch.chdir(pr.repo.path)
    monkeypatch.setattr(ci_paths, "gh", gh)
    out, err = io.StringIO(), io.StringIO()
    argv = [
        "--repository", REPOSITORY, "--workflow", "ci.yml", "--job", "check",
        "--action", "synchronize", "--base", pr.base, "--head", pr.head, "--before", pr.before,
    ]  # fmt: skip
    with redirect_stdout(out), redirect_stderr(err):
        code = ci_paths.main(argv)
    return code, out.getvalue(), err.getvalue()


def test_main_prints_only_paths_and_a_notice_naming_the_diff(
    make_repo: Callable[[], Repo], monkeypatch: pytest.MonkeyPatch
) -> None:
    pr = amend_archive(pull_request(make_repo))
    code, out, err = run_main(pr, passed(FakeGh(), pr.before), monkeypatch)
    assert code == 0
    assert out.splitlines() == decide(pr, passed(FakeGh(), pr.before)).paths
    assert err.startswith("::notice::")
    assert pr.before in err


def test_main_warns_when_it_falls_back_on_a_failed_read(
    make_repo: Callable[[], Repo], monkeypatch: pytest.MonkeyPatch
) -> None:
    pr = amend_archive(pull_request(make_repo))
    code, out, err = run_main(pr, FakeGh(fail=True), monkeypatch)
    assert code == 0
    assert out.splitlines() == whole(pr)
    assert err.startswith("::warning::")


def test_main_fails_when_even_the_whole_diff_can_t_be_listed(
    make_repo: Callable[[], Repo], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Then `changes` fails, and the jobs after it run everything."""
    pr = amend_archive(pull_request(make_repo))
    pr.base = "e" * 40
    code, out, err = run_main(pr, FakeGh(), monkeypatch)
    assert code == 1
    assert out == ""
    assert "::error::" in err


def test_the_script_is_delivered_and_starts_with_the_source_note() -> None:
    script = Path(ci_paths.__file__).read_text(encoding="utf-8")
    assert script.startswith("# Source: troupe-run/infrastructure.")
