"""An agent force-pushes only its own pull request's branch, with a lease on its full tip, and that
one push is granted (spec: pull-requests; worker-force-push design D1-D5)."""

import io
import json
import shlex
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import Repo, git
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from subprocess_deadline import SUBPROCESS_DEADLINE
from test_guard_review_threads import on_path, stub_gh

import guard
import guard_push

REAL_READ = guard.read_push_target
BRANCH = "fold-fixes"
REPOSITORY = "troupe-run/troupe"


class Worker:
    """A clone on a pull request branch, with origin on GitHub and origin/<branch> fetched."""

    def __init__(self, repo: Repo) -> None:
        self.repo = repo
        self.path = repo.path
        repo.switch(BRANCH)
        repo.write("work.txt", "work\n")
        repo.commit("feat: the work")
        self.fetched = repo.head()
        git(self.path, "remote", "add", "origin", f"https://github.com/{REPOSITORY}.git")
        git(self.path, "update-ref", f"refs/remotes/origin/{BRANCH}", self.fetched)
        git(self.path, "update-ref", "refs/remotes/origin/main", "main")
        git(self.path, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        repo.write("work.txt", "folded\n")
        git(self.path, "commit", "-q", "-a", "--amend", "--no-edit")

    def lease(self, sha: str | None = None, refspec: str = BRANCH) -> str:
        return f"git push --force-with-lease={BRANCH}:{sha or self.fetched} origin {refspec}"


@pytest.fixture
def worker(make_repo: Callable[[], Repo]) -> Worker:
    return Worker(make_repo())


def target(
    tip: str | None,
    *,
    default: str = "main",
    protected: bool = False,
    pull_requests: tuple[int, ...] = (596,),
) -> guard.PushTarget:
    return guard.PushTarget(default, tip, protected, pull_requests)


class GitHub:
    """GitHub, as the 2026-12-01 read of a troupe pull request branch answered: the tip the worker
    fetched, no rules, one open pull request from the same repository. Records each read."""

    def __init__(self, worker: Worker) -> None:
        self.reads: list[tuple[str, str]] = []
        self.answers = {BRANCH: target(worker.fetched)}

    def read(self, repository: str, branch: str) -> guard.PushTarget:
        self.reads.append((repository, branch))
        if branch not in self.answers:
            raise guard.PushLookupError(f"no fake answer for {branch}")
        return self.answers[branch]


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch, worker: Worker) -> GitHub:
    fake = GitHub(worker)
    monkeypatch.setattr(guard_push, "read_push_target", fake.read)
    return fake


def judge(command: str, cwd: Path) -> tuple[guard.Decision, bool]:
    return guard.judge_force_push(shlex.split(command), cwd)


def refusal(command: str, cwd: Path) -> guard.Decision:
    decision, granted = judge(command, cwd)
    assert decision.refused, f"{command} wasn't refused"
    assert decision.rule == "force-push"
    assert not granted
    return decision


# The one allowed shape (design D2)


@pytest.mark.parametrize(
    "shape",
    [
        "{lease}",
        "{lease_head}",
        "git push --force-with-lease={branch}:{sha} --force-if-includes origin {branch}",
        "git push --force-if-includes --force-with-lease={branch}:{sha} origin HEAD:{branch}",
    ],
)
def test_a_lease_on_the_tip_of_the_checked_out_pull_request_branch_is_allowed(
    worker: Worker, github: GitHub, shape: str
) -> None:
    command = shape.format(
        lease=worker.lease(),
        lease_head=worker.lease(refspec=f"HEAD:{BRANCH}"),
        branch=BRANCH,
        sha=worker.fetched,
    )
    assert judge(command, worker.path) == (guard.ALLOW, True)
    assert github.reads == [(REPOSITORY, BRANCH)]


def test_the_lease_push_through_git_c_reads_the_named_worktree(
    worker: Worker, github: GitHub, tmp_path: Path
) -> None:
    command = worker.lease().replace("git push", f"git -C {shlex.quote(str(worker.path))} push")
    assert judge(command, tmp_path) == (guard.ALLOW, True)


def test_a_sha_256_lease_is_full(worker: Worker, monkeypatch: pytest.MonkeyPatch) -> None:
    sha = "a" * 64
    monkeypatch.setattr(guard_push, "read_push_target", lambda r, b: target(sha))
    assert judge(worker.lease(sha), worker.path) == (guard.ALLOW, True)


# Force without a lease (design D1); each fix gives the allowed command, SHA written out (D3)


@pytest.mark.parametrize(
    "command",
    [
        "git push -f",
        "git push --force",
        f"git push --force origin {BRANCH}",
        f"git push -uf origin {BRANCH}",
        f"git push origin +{BRANCH}",
        f"git push origin +HEAD:{BRANCH}",
        "git push --mirror",
        f"git push --force-if-includes origin {BRANCH}",
        f"git push --forc origin {BRANCH}",
        f"git push --mirr origin {BRANCH}",
        f"git push -- origin +{BRANCH}",
    ],
)
def test_a_force_without_a_lease_is_refused_with_the_lease_command(
    worker: Worker, github: GitHub, command: str
) -> None:
    refused = refusal(command, worker.path)
    assert "without a lease" in refused.problem
    assert refused.fix == (
        f"Run {worker.lease()} (the SHA is origin/{BRANCH}, the tip you last fetched; check that's "
        "the one you mean to replace)."
    )
    assert github.reads == []


@pytest.mark.parametrize(
    "lease",
    [
        "--force-with-lease",
        f"--force-with-lease={BRANCH}",
        f"--force-with-lease={BRANCH}:",
        f"--force-with-lease={BRANCH}:abc1234",
        f"--force-with-lease={BRANCH}:origin/{BRANCH}",
        f"--force-with-lease={BRANCH}:$(git rev-parse origin/{BRANCH})",
        "--force-with",
    ],
)
def test_a_lease_without_a_full_sha_is_refused_with_the_sha_written_out(
    worker: Worker, github: GitHub, lease: str
) -> None:
    refused = refusal(f"git push {lease} origin {BRANCH}", worker.path)
    assert "without a full SHA written out" in refused.problem
    assert "any fetch quietly brings up to date" in refused.problem
    assert worker.lease() in refused.fix
    assert github.reads == []


def test_with_no_remote_tracking_ref_the_fix_says_to_fetch_first(
    worker: Worker, github: GitHub
) -> None:
    git(worker.path, "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
    refused = refusal("git push -f", worker.path)
    assert refused.fix.startswith(f"Fetch first (git fetch origin {BRANCH})")
    assert f"--force-with-lease={BRANCH}:<the full SHA of origin/{BRANCH}>" in refused.fix


def test_the_fix_keeps_the_worktree_named_by_git_c(
    worker: Worker, github: GitHub, tmp_path: Path
) -> None:
    path = shlex.quote(str(worker.path))
    refused = refusal(f"git -C {path} push -f", tmp_path)
    assert f"git -C {path} push --force-with-lease={BRANCH}:{worker.fetched}" in refused.fix


# The branch moved on GitHub (D3)


def test_a_lease_on_a_tip_github_no_longer_has_is_refused(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    newer = "b" * 40
    github.answers[BRANCH] = target(newer)
    refused = refusal(worker.lease(), worker.path)
    assert f"tip on GitHub is {newer[:7]}: someone pushed since" in refused.problem
    assert f"git log {worker.fetched[:12]}..origin/{BRANCH}" in refused.fix
    assert "rebase onto it" in refused.fix
    assert newer not in refused.fix


def test_a_branch_that_isn_t_on_github_is_refused(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    github.answers[BRANCH] = target(None)
    refused = refusal(worker.lease(), worker.path)
    assert "isn't on GitHub" in refused.problem
    assert f"git push -u origin {BRANCH}" in refused.fix


# The default branch and protected branches (D3)

APP_RULES = {"totalCount": 2}
"""What the 2026-12-01 read answered for a Dependabot branch (UPDATE and CREATION rules), as the
query counts them. release-please's branches in troupe carry the same two (tofu/release.tf)."""


@pytest.mark.parametrize(
    "branch", ["release-please--branches--main", "dependabot/uv/hypothesis-6.170.17"]
)
def test_an_app_s_branch_is_refused_as_protected(
    worker: Worker, github: GitHub, branch: str
) -> None:
    git(worker.path, "switch", "-q", "-c", branch)
    git(worker.path, "update-ref", f"refs/remotes/origin/{branch}", worker.fetched)
    found = {
        **PAYLOAD["data"]["repository"],
        "ref": {
            "target": {"oid": worker.fetched},
            "branchProtectionRule": None,
            "rules": APP_RULES,
        },
    }
    github.answers[branch] = guard._push_target(found, REPOSITORY)
    command = f"git push --force-with-lease={branch}:{worker.fetched} origin {branch}"
    refused = refusal(command, worker.path)
    assert f"GitHub protects {branch}" in refused.problem


@pytest.mark.parametrize(
    "command",
    ["git push --force origin main", "git push origin +main", "git push -f origin HEAD:main"],
)
def test_force_pushing_main_from_a_pull_request_branch_is_refused(
    worker: Worker, github: GitHub, command: str
) -> None:
    refused = refusal(command, worker.path)
    assert "main is the default branch" in refused.problem
    assert "open a pull request" in refused.fix


def test_a_lease_push_while_on_main_is_refused(worker: Worker, github: GitHub) -> None:
    git(worker.path, "switch", "-q", "main")
    refused = refusal(f"git push --force-with-lease=main:{'c' * 40} origin main", worker.path)
    assert "default branch" in refused.problem


def test_a_renamed_default_branch_is_refused_by_github_s_answer(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    git(worker.path, "symbolic-ref", "-d", "refs/remotes/origin/HEAD")
    github.answers[BRANCH] = target(worker.fetched, default=BRANCH)
    refused = refusal(worker.lease(), worker.path)
    assert f"{BRANCH} is {REPOSITORY}'s default branch" in refused.problem


def test_a_protected_branch_is_refused(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    github.answers[BRANCH] = target(worker.fetched, protected=True)
    refused = refusal(worker.lease(), worker.path)
    assert "GitHub protects" in refused.problem
    assert refused.fix == "Ask the owner."


# Only the checked-out branch, only with an open pull request here (D3)


@pytest.mark.parametrize(
    "command",
    [
        f"git push --force-with-lease=other-change:{'d' * 40} origin other-change",
        f"git push --force-with-lease={BRANCH}:{'d' * 40} origin HEAD:other-change",
        "git push -f origin other-change",
    ],
)
def test_another_branch_than_the_checked_out_one_is_refused(
    worker: Worker, github: GitHub, command: str
) -> None:
    refused = refusal(command, worker.path)
    assert "rewrites other-change" in refused.problem
    assert f"checked out ({BRANCH})" in refused.problem
    assert github.reads == []


def test_a_lease_naming_another_branch_than_the_one_pushed_is_refused(
    worker: Worker, github: GitHub
) -> None:
    refused = refusal(
        f"git push --force-with-lease=other:{worker.fetched} origin {BRANCH}", worker.path
    )
    assert "the lease names other" in refused.problem


def test_a_branch_with_no_open_pull_request_here_is_refused(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    github.answers[BRANCH] = target(worker.fetched, pull_requests=())
    refused = refusal(worker.lease(), worker.path)
    assert f"{BRANCH} has no open pull request in {REPOSITORY}" in refused.problem
    assert "gh pr create --draft" in refused.fix


def test_a_detached_head_is_refused(worker: Worker, github: GitHub) -> None:
    git(worker.path, "switch", "-q", "--detach")
    refused = refusal("git push -f", worker.path)
    assert "no branch is checked out" in refused.problem


# Another remote, and anything added to the shape (D2)


@pytest.mark.parametrize("remote", ["upstream", f"https://github.com/{REPOSITORY}.git"])
def test_another_remote_is_refused_with_the_origin_command(
    worker: Worker, github: GitHub, remote: str
) -> None:
    git(worker.path, "remote", "add", "upstream", f"https://github.com/{REPOSITORY}.git")
    command = worker.lease().replace(" origin ", f" {remote} ")
    refused = refusal(command, worker.path)
    assert f"goes to {remote}" in refused.problem
    assert worker.lease() in refused.fix


@pytest.mark.parametrize(
    "added",
    [
        "--tags",
        "--all",
        "-u",
        "--delete",
        "-v",
        "--repo=origin",
        "-o ci.skip",
    ],
)
def test_an_option_added_to_the_lease_push_is_refused(
    worker: Worker, github: GitHub, added: str
) -> None:
    command = worker.lease().replace("git push ", f"git push {added} ")
    refused = refusal(command, worker.path)
    assert "one exact shape" in refused.problem
    assert worker.lease() in refused.fix
    assert github.reads == []


@pytest.mark.parametrize(
    "command",
    [
        "{lease} main",
        "{lease} {branch}",
        "git push --force-with-lease={branch}:{sha} origin",
        "git push --force-with-lease={branch}:{sha} origin refs/heads/{branch}",
        "git push --force-with-lease={branch}:{sha} -- origin {branch}",
        "git -c push.default=current push --force-with-lease={branch}:{sha} origin {branch}",
        "git --git-dir=.git push --force-with-lease={branch}:{sha} origin {branch}",
    ],
)
def test_a_refspec_or_global_option_added_to_the_lease_push_is_refused(
    worker: Worker, github: GitHub, command: str
) -> None:
    text = command.format(lease=worker.lease(), branch=BRANCH, sha=worker.fetched)
    decision, granted = judge(text, worker.path)
    assert decision.refused
    assert not granted
    assert github.reads == []


# Ordinary pushes aren't judged (design D1)


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        f"git push origin {BRANCH}",
        f"git push -u origin {BRANCH}",
        "git push --follow-tags",
        "git push -o f origin HEAD",
        "git push -of",
        f"git push --repo=+{BRANCH}",
        "git push --no-force-with-lease",
        "git status --force",
        "git fetch -f origin",
    ],
)
def test_an_ordinary_push_isn_t_judged_and_reads_nothing(
    worker: Worker, github: GitHub, command: str
) -> None:
    assert judge(command, worker.path) == (guard.ALLOW, False)
    assert github.reads == []


# Throwaway repositories (D3 step 1)


@pytest.mark.parametrize(
    "command", ["git push -f", "git push --force origin main", "git push --mirror"]
)
def test_any_force_push_to_a_deletable_throwaway_repository_is_allowed_but_not_granted(
    worker: Worker, github: GitHub, command: str
) -> None:
    git(worker.path, "remote", "set-url", "origin", "git@github.com:troupe-run/infra-probe-452.git")
    assert judge(command, worker.path) == (guard.ALLOW, False)
    assert github.reads == []


@pytest.mark.parametrize("name", ["spike-fold", "bakeoff-2026"])
def test_a_kept_throwaway_repository_is_judged(worker: Worker, github: GitHub, name: str) -> None:
    git(worker.path, "remote", "set-url", "origin", f"https://github.com/troupe-run/{name}")
    assert "without a lease" in refusal("git push -f", worker.path).problem


def test_an_origin_that_isn_t_on_github_is_refused(worker: Worker, github: GitHub) -> None:
    git(worker.path, "remote", "set-url", "origin", "https://gitlab.com/troupe-run/troupe.git")
    refused = refusal(worker.lease(), worker.path)
    assert "doesn't name a repository on github.com" in refused.problem
    assert github.reads == []


# Reading GitHub (D4)


@pytest.fixture
def real_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard_push, "read_push_target", REAL_READ)


PAYLOAD = {
    "data": {
        "repository": {
            "defaultBranchRef": {"name": "main"},
            "ref": {
                "target": {"oid": "11efdffc73f115158d56e7d8c387a24308f23fc3"},
                "branchProtectionRule": None,
                "rules": {"totalCount": 0},
            },
            "pullRequests": {
                "nodes": [
                    {"number": 596, "headRepository": {"nameWithOwner": "troupe-run/troupe"}},
                    {"number": 7, "headRepository": {"nameWithOwner": "someone/troupe"}},
                ]
            },
        }
    }
}


def test_the_read_asks_for_the_branch_in_one_query_and_keeps_same_repository_pull_requests(
    real_read: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    on_path(monkeypatch, stub_gh(tmp_path / "bin", json.dumps(PAYLOAD)))
    read = guard.read_push_target(REPOSITORY, BRANCH)
    assert read == guard.PushTarget(
        "main", "11efdffc73f115158d56e7d8c387a24308f23fc3", False, (596,)
    )
    assert guard._cached_push_target(REPOSITORY, BRANCH) == read
    assert guard._cached_push_target(REPOSITORY, BRANCH) == read
    calls = [
        json.loads(line) for line in (tmp_path / "bin" / "calls.jsonl").read_text().splitlines()
    ]
    assert len(calls) == 2, "one read, then one for both cached calls"
    assert calls[0][:2] == ["api", "graphql"]
    assert f"qualified=refs/heads/{BRANCH}" in calls[0]
    assert f"branch={BRANCH}" in calls[0]
    assert "owner=troupe-run" in calls[0]
    assert "name=troupe" in calls[0]


@pytest.mark.parametrize(
    ("ref", "protected", "tip"),
    [
        ({"target": {"oid": "A" * 40}, "branchProtectionRule": None, "rules": {"totalCount": 2}},
         True, "a" * 40),
        ({"target": {"oid": "a" * 40}, "branchProtectionRule": {"pattern": "main"},
          "rules": {"totalCount": 0}}, True, "a" * 40),
        (None, False, None),
    ],
)  # fmt: skip
def test_rules_or_a_protection_rule_make_a_branch_protected(
    ref: object, protected: bool, tip: str | None
) -> None:
    found = {**PAYLOAD["data"]["repository"], "ref": ref}
    read = guard._push_target(found, REPOSITORY)
    assert (read.protected, read.tip) == (protected, tip)


def test_a_fork_s_pull_request_isn_t_one_here() -> None:
    found = dict(PAYLOAD["data"]["repository"])
    found["pullRequests"] = {
        "nodes": [{"number": 7, "headRepository": {"nameWithOwner": "someone/troupe"}}]
    }
    assert guard._push_target(found, REPOSITORY).pull_requests == ()


@pytest.mark.parametrize(
    ("stdout", "status", "said"),
    [
        ("", 1, "gh exited with 1"),
        ("not json", 0, "isn't JSON"),
        (json.dumps({"errors": [{"message": "Could not resolve"}]}), 0, "no repository"),
        (json.dumps({"data": {"repository": {"defaultBranchRef": None}}}), 0, "no default branch"),
    ],
)
def test_a_read_that_fails_refuses_the_force_push(
    worker: Worker,
    real_read: None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stdout: str,
    status: int,
    said: str,
) -> None:
    on_path(monkeypatch, stub_gh(tmp_path / "bin", stdout, status))
    refused = refusal(worker.lease(), worker.path)
    assert "couldn't be read from GitHub" in refused.problem
    assert said in refused.problem
    assert "ask the owner" in refused.fix


def test_no_gh_refuses_the_force_push(
    worker: Worker, real_read: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("shutil.which", lambda name: None)
    assert "gh wasn't found" in refusal(worker.lease(), worker.path).problem


def test_a_read_that_outlives_its_timeout_refuses_the_force_push(
    worker: Worker, real_read: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    on_path(monkeypatch, stub_gh(tmp_path / "bin", "{}", sleep=30))
    monkeypatch.setattr(guard_push, "REVIEW_LOOKUP_TIMEOUT_SECONDS", 1.0)
    assert "more than 1 second" in refusal(worker.lease(), worker.path).problem


# Every command a shell line runs is judged (task 2.3)


@pytest.mark.parametrize(
    "command", ["true && git push -f", "bash -c 'git push --force origin main'", "(git push -f)"]
)
def test_a_force_push_inside_a_shell_line_is_refused(
    worker: Worker, github: GitHub, command: str
) -> None:
    decisions = guard.shell_decisions(command, worker.path)
    assert any(decision.rule == "force-push" for decision in decisions)


def hook(worker: Worker, command: str, tool: str = "Bash") -> dict[str, str] | None:
    payload: dict[str, object] = {
        "tool_name": tool,
        "tool_input": {"command": command},
        "cwd": str(worker.path),
    }
    out = io.StringIO()
    assert guard.run_claude_pre_tool_use(payload, stdout=out) == 0
    text = out.getvalue()
    return json.loads(text)["hookSpecificOutput"] if text else None


@pytest.mark.parametrize(
    "command", ["true && git push -f", "bash -c 'git push --force origin main'"]
)
def test_the_hook_refuses_a_force_push_inside_a_shell_line(
    worker: Worker, github: GitHub, command: str
) -> None:
    said = hook(worker, command)
    assert said is not None
    assert said["permissionDecision"] == "deny"
    assert "force-push" in said["permissionDecisionReason"]


@pytest.mark.parametrize("command", ["git push", f"git push -u origin {BRANCH}"])
def test_the_hook_answers_nothing_for_an_ordinary_push(
    worker: Worker, github: GitHub, reviewed: None, command: str
) -> None:
    assert hook(worker, command) is None
    assert github.reads == []


def test_powershell_judges_a_force_push_as_bash_does(worker: Worker, github: GitHub) -> None:
    said = hook(worker, "git push -f", tool="PowerShell")
    assert said is not None
    assert said["permissionDecision"] == "deny"
    assert "force-push" in said["permissionDecisionReason"]


# The grant (design D5)


@pytest.fixture
def reviewed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "guard_is_reviewed", lambda root: True)


def test_the_allowed_lease_push_is_granted(worker: Worker, github: GitHub, reviewed: None) -> None:
    said = hook(worker, worker.lease())
    assert said == {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": (
            "guard: a lease push of this branch's own pull request, on its tip (granted)."
        ),
    }
    assert github.reads == [(REPOSITORY, BRANCH)]


def test_a_guard_edited_on_a_branch_doesn_t_grant_the_lease_push(
    worker: Worker, github: GitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(guard, "guard_is_reviewed", lambda root: False)
    assert hook(worker, worker.lease()) is None
    said = hook(worker, "git push -f")
    assert said is not None
    assert said["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "{lease} && echo done",
        "GIT_TRACE=1 {lease}",
        "{lease} > out.txt",
    ],
)
def test_a_lease_push_with_shell_syntax_isn_t_granted(
    worker: Worker, github: GitHub, reviewed: None, command: str
) -> None:
    said = hook(worker, command.format(lease=worker.lease()))
    assert said is None or said["permissionDecision"] != "allow"


def test_a_lease_whose_sha_the_shell_fills_in_is_refused_not_granted(
    worker: Worker, github: GitHub, reviewed: None
) -> None:
    command = (
        f"git push --force-with-lease={BRANCH}:$(git rev-parse origin/{BRANCH}) origin {BRANCH}"
    )
    said = hook(worker, command)
    assert said is not None
    assert said["permissionDecision"] == "deny"


def test_the_lease_push_through_powershell_isn_t_granted(
    worker: Worker, github: GitHub, reviewed: None
) -> None:
    assert hook(worker, worker.lease(), tool="PowerShell") is None


def test_a_throwaway_force_push_isn_t_granted(
    worker: Worker, github: GitHub, reviewed: None
) -> None:
    git(worker.path, "remote", "set-url", "origin", "https://github.com/troupe-run/infra-probe-1")
    assert hook(worker, "git push -f") is None


# Property: the rule judges exactly what git push treats as a force (design D1; differential
# against an option table written out separately from the guard's)

ORDINARY = [
    "-u", "-v", "-q", "-n", "--tags", "--follow-tags", "--atomic", "--dry-run", "--porcelain",
    "--set-upstream", "--no-force-with-lease", "--no-force-if-includes", "--prune", "--all",
]  # fmt: skip
FORCING = [
    "-f", "--force", "--mirror", "--force-with-lease", "--force-if-includes", "-uf", "-fv",
    f"--force-with-lease={BRANCH}", f"--force-with-lease={BRANCH}:{'e' * 40}",
]  # fmt: skip
REFSPECS = [BRANCH, f"HEAD:{BRANCH}", f"+{BRANCH}", f"+HEAD:{BRANCH}", "main", "+main"]


# Each forcing example runs four git reads, so load can push one past the default deadline (#545).
@settings(
    suppress_health_check=[HealthCheck.function_scoped_fixture],
    max_examples=150,
    deadline=SUBPROCESS_DEADLINE,
)
@given(
    options=st.lists(st.sampled_from(ORDINARY + FORCING), max_size=4),
    refspecs=st.lists(st.sampled_from(REFSPECS), max_size=2),
)
def test_every_force_is_judged_and_no_ordinary_push_is(
    worker: Worker, github: GitHub, options: list[str], refspecs: list[str]
) -> None:
    words = ["git", "push", *options, *(["origin", *refspecs] if refspecs else [])]
    forced = any(option in FORCING for option in options) or any(
        refspec.startswith("+") for refspec in refspecs
    )
    decision, granted = guard.judge_force_push(words, worker.path)
    if forced:
        assert decision.refused or granted
    else:
        assert (decision, granted) == (guard.ALLOW, False)


# git's global options that take a value (read-command-flag-values design D5; #601): the value
# isn't read as the subcommand, so the push is still judged.


@pytest.mark.parametrize(
    "command",
    [
        "git --namespace x push --force origin main",
        "git --attr-source HEAD push -f origin main",
        "git --shallow-file f --config-env user.name=N push --force origin main",
    ],
)
def test_a_force_push_after_a_global_option_s_value_is_judged(
    worker: Worker, github: GitHub, command: str
) -> None:
    refusal(command, worker.path)


# The docs show the command the guard grants (task 3.2)


@pytest.mark.docs
def test_the_documented_lease_push_is_the_shape_the_guard_grants(
    worker: Worker, github: GitHub
) -> None:
    from conftest import REPO

    doc = (REPO / "docs" / "development-workflow.md").read_text(encoding="utf-8")
    section = doc.split("It also grants one `git` command", 1)[1]
    shown = section.split("```bash\n", 1)[1].split("\n```", 1)[0]
    command = shown.replace("<branch>", BRANCH).replace("<full sha>", worker.fetched)
    assert judge(command, worker.path) == (guard.ALLOW, True)
