"""Tasks 4.1-4.3: overrides are granted by a person, used once, logged, and never self-granted."""

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import SCRIPTS, Repo, clean_env, git

import guard


def override_dir(repo: Repo) -> Path:
    return repo.path / ".git" / guard.GUARD_DIR


def grant(repo: Repo, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "guard.py"), "override", *args],
        cwd=repo.path,
        capture_output=True,
        text=True,
        check=False,
        env=clean_env(),
    )


def log_lines(repo: Repo) -> list[dict[str, str]]:
    log = override_dir(repo) / "overrides.jsonl"
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


# Task 4.1: granting


def test_granting_an_override_records_the_rule_reason_and_who(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    result = grant(repo, "commit-on-main", "--reason", "hotfix while CI is down")
    assert result.returncode == 0, result.stderr
    record = json.loads((override_dir(repo) / "override.json").read_text(encoding="utf-8"))
    assert record["rule"] == "commit-on-main"
    assert record["reason"] == "hotfix while CI is down"
    assert record["granted_by"] == "tester@example.com"
    assert record["granted_at"]


def test_an_unknown_rule_can_t_be_overridden(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    assert grant(repo, "made-up-rule", "--reason", "x").returncode != 0
    assert not (override_dir(repo) / "override.json").exists()


def test_tampering_can_never_be_overridden(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    assert grant(repo, guard.TAMPER_RULE, "--reason", "x").returncode != 0


def test_the_ci_only_openspec_rule_can_t_be_overridden(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    result = grant(repo, guard.OPENSPEC_RULE, "--reason", "x")
    assert result.returncode == 2
    assert "invalid choice: 'openspec-strict'" in result.stderr
    assert not (override_dir(repo) / "override.json").exists()


def test_an_override_needs_a_reason(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    assert grant(repo, "commit-on-main", "--reason", "  ").returncode != 0


def test_an_override_needs_an_identity(
    make_repo: Callable[[], Repo], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = make_repo()
    git(repo.path, "config", "--unset", "user.email")
    empty = tmp_path / "empty.gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    with pytest.raises(SystemExit, match=r"user\.email"):
        guard.grant_override(repo.path, "commit-on-main", "x")


# Task 4.2: using it once, and the log


def test_a_git_hook_override_allows_one_commit_then_the_rule_applies_again(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.hooks_on()
    assert grant(repo, "commit-on-main", "--reason", "emergency fix").returncode == 0

    repo.write("a.txt", "a\n")
    first = repo.commit("fix: emergency")
    assert first.returncode == 0, first.stderr
    [entry] = log_lines(repo)
    assert entry["rule"] == "commit-on-main"
    assert entry["reason"] == "emergency fix"
    assert entry["used_at"]
    assert "commit on main" in entry["allowed"]
    assert not (override_dir(repo) / "override.json").exists()

    repo.write("b.txt", "b\n")
    second = repo.commit("fix: another")
    assert second.returncode != 0
    assert "guard: commit-on-main:" in second.stderr


def test_a_schema_commit_type_override_allows_one_commit_then_the_rule_applies_again(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.write("protocol/schemas/a.schema.json", "{}\n")
    repo.hooks_on()
    repo.change("add-thing")
    repo.switch("add-thing")
    repo.commit("docs(openspec): propose add-thing")
    assert (
        grant(
            repo, "schema-commit-type", "--reason", "work in progress, reworded before the push"
        ).returncode
        == 0
    )

    repo.write("protocol/schemas/a.schema.json", "{ }\n")
    first = repo.commit("style(protocol): space the schema")
    assert first.returncode == 0, first.stderr
    [entry] = log_lines(repo)
    assert entry["rule"] == "schema-commit-type"
    assert entry["reason"] == "work in progress, reworded before the push"
    assert "style(protocol): space the schema" in entry["allowed"]

    repo.write("protocol/schemas/a.schema.json", "{  }\n")
    second = repo.commit("style(protocol): space it again")
    assert second.returncode != 0
    assert "guard: schema-commit-type:" in second.stderr


def test_an_override_for_one_rule_doesn_t_unlock_another(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.hooks_on()
    repo.change("add-thing")
    repo.switch("add-thing")
    assert grant(repo, "commit-on-main", "--reason", "x").returncode == 0
    result = repo.commit("Not conventional")
    assert "guard: commit-message:" in result.stderr
    assert (override_dir(repo) / "override.json").exists()


def test_a_claude_rule_override_allows_one_edit_and_is_logged(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    assert grant(repo, "edit-branch-change", "--reason", "fix a typo on main").returncode == 0
    payload: dict[str, object] = {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(repo.path / "README.md")},
        "cwd": str(repo.path),
    }
    import io

    first, second = io.StringIO(), io.StringIO()
    guard.run_claude_pre_tool_use(payload, stdout=first)
    guard.run_claude_pre_tool_use(payload, stdout=second)
    assert first.getvalue() == ""
    assert "edit-branch-change" in second.getvalue()
    [entry] = log_lines(repo)
    assert entry["rule"] == "edit-branch-change"
    assert entry["allowed"].startswith("Edit ")


# Task 4.3: an agent can't grant itself one


@pytest.mark.parametrize(
    "command",
    [
        "uv run scripts/guard.py override commit-on-main --reason x",
        "python scripts/guard.py override skip-hooks --reason 'agent says so'",
        "echo '{}' > .git/troupe-guard/override.json",
        "cat .git/troupe-guard/overrides.jsonl",
    ],
)
def test_agent_commands_that_grant_or_touch_overrides_are_refused(command: str) -> None:
    [decision] = guard.shell_decisions(command, Path.cwd())
    assert decision.rule == guard.TAMPER_RULE


@pytest.mark.parametrize(
    "command",
    [
        "git commit -q -F - <<'EOF'\nfeat: document `scripts/guard.py override <rule>`\nEOF",
        "git commit -m 'docs: explain how .git/troupe-guard overrides are logged'",
    ],
)
def test_a_commit_message_that_mentions_the_override_isn_t_tampering(command: str) -> None:
    """Found live: the guard refused its own commit, whose message described the command."""
    assert not any(d.refused for d in guard.shell_decisions(command, Path.cwd()))


def test_a_tamper_refusal_isn_t_unlocked_by_a_pending_override(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change("add-thing")
    repo.switch("add-thing")
    assert grant(repo, "skip-hooks", "--reason", "x").returncode == 0
    decision = guard.edit_decision(repo.path, ".git/troupe-guard/override.json", "add-thing")
    assert not guard.consume_override(repo.path, decision, "edit")
    assert (override_dir(repo) / "override.json").exists()


# override-worktree-check-limit-535: what must stay the same (design item 6)


def test_a_used_override_s_log_line_keeps_its_fields_and_their_meanings(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.hooks_on()
    assert grant(repo, "commit-on-main", "--reason", "emergency fix").returncode == 0
    granted = json.loads((override_dir(repo) / "override.json").read_text(encoding="utf-8"))
    repo.write("a.txt", "a\n")
    assert repo.commit("fix: emergency").returncode == 0
    [entry] = log_lines(repo)
    assert {"rule", "reason", "granted_by", "granted_at", "used_at", "allowed"} <= set(entry)
    assert entry["rule"] == "commit-on-main"
    assert entry["reason"] == "emergency fix"
    assert entry["granted_by"] == "tester@example.com"
    assert entry["granted_at"] == granted["granted_at"]
    assert entry["used_at"] >= entry["granted_at"]
    assert entry["allowed"] == "commit on main"


# override-worktree-check-limit-535: an override applies only where it was granted (#535)


def add_worktree(repo: Repo, branch: str) -> Repo:
    path = repo.path.parent / f"{repo.path.name}-{branch}"
    git(repo.path, "worktree", "add", "-q", "-b", branch, str(path))
    return Repo(path)


def own_override_dir(repo: Repo) -> Path:
    """The worktree's own git directory's override directory (design D1)."""
    git_dir = git(repo.path, "rev-parse", "--absolute-git-dir").stdout.strip()
    return Path(git_dir) / guard.GUARD_DIR


def refuse(rule: str) -> guard.Decision:
    return guard.Decision(rule, "it was refused.", "do the thing.")


def where(repo: Repo) -> str:
    return str(repo.path.resolve())


def test_a_commit_in_another_worktree_is_still_checked_while_an_override_is_pending(
    make_repo: Callable[[], Repo],
) -> None:
    """#535: troupe #650's override was used up by #652's commit in another worktree."""
    from conftest import FAILING_CHECK

    repo = make_repo()
    repo.change("a-work")
    repo.change("b-work")
    repo.hooks_on(FAILING_CHECK)
    first, second = add_worktree(repo, "a-work"), add_worktree(repo, "b-work")
    assert grant(first, "commit-checks", "--reason", "#650's check is slow").returncode == 0

    second.write("b.txt", "b\n")
    refused = second.commit("feat: b")
    assert refused.returncode != 0
    assert "guard: commit-checks:" in refused.stderr
    assert log_lines(repo) == []
    assert (own_override_dir(first) / "override.json").is_file()

    first.write("a.txt", "a\n")
    allowed = first.commit("feat: a")
    assert allowed.returncode == 0, allowed.stderr
    [entry] = log_lines(repo)
    assert entry["allowed"] == "commit on a-work"
    assert entry["worktree"] == where(first)
    assert entry["branch"] == "a-work"


def test_an_override_granted_in_a_worktree_is_kept_in_its_own_git_directory(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    other = add_worktree(repo, "a-work")
    assert grant(other, "commit-on-main", "--reason", "x").returncode == 0
    assert (own_override_dir(other) / "override.json").is_file()
    assert not (override_dir(repo) / "override.json").exists()


def test_the_grant_message_names_the_rule_the_worktree_and_the_branch(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    other = add_worktree(repo, "a-work")
    result = grant(other, "commit-checks", "--reason", "x")
    assert result.returncode == 0, result.stderr
    assert "'commit-checks'" in result.stdout
    assert "branch 'a-work'" in result.stdout
    assert where(other) in result.stdout


def test_a_used_override_s_log_line_records_the_worktree_and_branch(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    guard.grant_override(repo.path, "commit-on-main", "x")
    assert guard.first_refusal(repo.path, [refuse("commit-on-main")], "act") is None
    [entry] = log_lines(repo)
    assert entry["worktree"] == where(repo)
    assert entry["branch"] == "main"


def test_an_override_for_another_branch_is_refused_named_and_kept(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.switch("a-work")
    guard.grant_override(repo.path, "commit-checks", "x")
    repo.switch("b-work")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on b-work")
    assert refusal is not None
    assert refusal.rule == "commit-checks"
    assert "branch 'a-work'" in refusal.problem
    assert where(repo) in refusal.problem
    assert (override_dir(repo) / "override.json").is_file()
    assert log_lines(repo) == []


def test_an_override_for_another_worktree_path_is_refused_named_and_kept(
    make_repo: Callable[[], Repo], tmp_path: Path
) -> None:
    """A worktree removed and added again under the same name, for other work (design D2)."""
    repo = make_repo()
    guard.grant_override(repo.path, "commit-checks", "x")
    pending = override_dir(repo) / "override.json"
    record = json.loads(pending.read_text(encoding="utf-8"))
    elsewhere = str(tmp_path / "gone")
    pending.write_text(json.dumps({**record, "worktree": elsewhere}), encoding="utf-8")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on main")
    assert refusal is not None
    assert elsewhere in refusal.problem
    assert pending.is_file()


def test_an_override_that_doesn_t_say_where_it_applies_is_never_used(
    make_repo: Callable[[], Repo],
) -> None:
    """One granted by the guard before overrides were scoped (design D3)."""
    repo = make_repo()
    pending = override_dir(repo) / "override.json"
    pending.parent.mkdir(parents=True)
    old = {
        "rule": "commit-checks",
        "reason": "x",
        "granted_by": "tester@example.com",
        "granted_at": "2026-12-07T19:40:00+00:00",
    }
    pending.write_text(json.dumps(old), encoding="utf-8")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on main")
    assert refusal is not None
    assert "doesn't say where it applies" in refusal.problem
    assert "grant it again" in refusal.problem
    assert pending.is_file()
    assert log_lines(repo) == []


@pytest.mark.parametrize("text", ["not json", "[]", '"commit-checks"'])
def test_an_unreadable_override_is_refused_not_a_crash(
    make_repo: Callable[[], Repo], text: str
) -> None:
    repo = make_repo()
    pending = override_dir(repo) / "override.json"
    pending.parent.mkdir(parents=True)
    pending.write_text(text, encoding="utf-8")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on main")
    assert refusal is not None
    assert refusal.rule == "commit-checks"
    assert "couldn't be read" in refusal.problem
    assert pending.is_file()


def test_a_mismatch_for_another_rule_isn_t_mentioned(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.switch("a-work")
    guard.grant_override(repo.path, "commit-on-main", "x")
    repo.switch("b-work")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on b-work")
    assert refusal == refuse("commit-checks")


def test_an_override_is_used_during_a_rebase_of_its_branch(make_repo: Callable[[], Repo]) -> None:
    """Invariant: current_branch reads the branch from the rebase in progress (design D2)."""
    repo = make_repo()
    repo.switch("a-work")
    repo.write("README.md", "ours\n")
    repo.commit("docs: ours")
    git(repo.path, "switch", "-q", "main")
    repo.write("README.md", "theirs\n")
    repo.commit("docs: theirs")
    git(repo.path, "switch", "-q", "a-work")
    guard.grant_override(repo.path, "commit-checks", "x")
    assert git(repo.path, "rebase", "main", check=False).returncode != 0  # stops on the conflict
    assert git(repo.path, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == "HEAD"
    assert guard.first_refusal(repo.path, [refuse("commit-checks")], "commit") is None
    [entry] = log_lines(repo)
    assert entry["branch"] == "a-work"


def test_an_override_can_t_be_granted_on_a_detached_head(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    git(repo.path, "switch", "-q", "--detach")
    with pytest.raises(SystemExit, match=r"check out the branch"):
        guard.grant_override(repo.path, "commit-checks", "x")
    assert not (override_dir(repo) / "override.json").exists()


def test_an_edit_from_a_linked_worktree_into_the_git_directory_is_tampering(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change("b-work")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "-m", "docs: add b-work")
    other = add_worktree(repo, "b-work")
    targets = [
        override_dir(repo) / "override.json",
        own_override_dir(other) / "override.json",
        repo.path / ".git" / "config",
    ]
    for target in targets:
        decision = guard.edit_decision(other.path, str(target), "b-work")
        assert decision.rule == guard.TAMPER_RULE, target


# override-worktree-check-limit-535: the review's findings


def test_a_git_hook_judges_its_own_worktree_whatever_claude_project_dir_names(
    make_repo: Callable[[], Repo],
) -> None:
    """A commit in one worktree, made from a session whose project is another, mustn't use the
    other's override, or be judged as the other (design D9)."""
    from conftest import FAILING_CHECK

    repo = make_repo()
    repo.change("a-work")
    repo.change("b-work")
    repo.hooks_on(FAILING_CHECK)
    first, second = add_worktree(repo, "a-work"), add_worktree(repo, "b-work")
    assert grant(first, "commit-checks", "--reason", "x").returncode == 0
    second.write("b.txt", "b\n")
    git(second.path, "add", "b.txt")
    refused = subprocess.run(
        ["git", "commit", "-q", "-m", "feat: b"],
        cwd=second.path,
        capture_output=True,
        text=True,
        check=False,
        env={**clean_env(), "CLAUDE_PROJECT_DIR": str(first.path)},
    )
    assert refused.returncode != 0
    assert "guard: commit-checks:" in refused.stderr
    assert (own_override_dir(first) / "override.json").is_file()


@pytest.mark.parametrize(("worktree", "branch"), [("", "main"), (None, "main"), ("/x", "")])
def test_an_override_that_only_partly_says_where_it_applies_is_never_used(
    make_repo: Callable[[], Repo], worktree: str | None, branch: str
) -> None:
    repo = make_repo()
    guard.grant_override(repo.path, "commit-checks", "x")
    pending = override_dir(repo) / "override.json"
    record = {**json.loads(pending.read_text(encoding="utf-8")), "branch": branch}
    if worktree is None:
        del record["worktree"]
    else:
        record["worktree"] = worktree
    pending.write_text(json.dumps(record), encoding="utf-8")
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on main")
    assert refusal is not None
    assert "doesn't say where it applies" in refusal.problem
    assert pending.is_file()


def test_an_override_another_hook_used_first_isn_t_used_twice(
    make_repo: Callable[[], Repo], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two hooks at once both read it; only the one whose unlink succeeds uses it."""
    repo = make_repo()
    guard.grant_override(repo.path, "commit-checks", "x")

    def gone(self: Path, missing_ok: bool = False) -> None:
        raise FileNotFoundError(self)

    monkeypatch.setattr(Path, "unlink", gone)
    refusal = guard.first_refusal(repo.path, [refuse("commit-checks")], "commit on main")
    assert refusal == refuse("commit-checks")
    assert log_lines(repo) == []


def test_an_edit_into_the_git_directory_in_another_case_is_tampering(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change("b-work")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "-m", "docs: add b-work")
    other = add_worktree(repo, "b-work")
    shouted = repo.path / ".GIT" / "config"
    if not shouted.exists():
        pytest.skip("this volume is case-sensitive, so .GIT isn't .git")
    for root in (repo.path, other.path):
        assert guard.edit_decision(root, str(shouted), "b-work").rule == guard.TAMPER_RULE


def test_a_bare_repository_s_worktree_inside_its_git_directory_is_edited_as_a_working_tree(
    make_repo: Callable[[], Repo], tmp_path: Path
) -> None:
    source = make_repo()
    bare = tmp_path / "bare.git"
    git(tmp_path, "clone", "-q", "--bare", str(source.path), str(bare))
    tree = bare / "trees" / "b-work"
    git(bare, "worktree", "add", "-q", "-b", "b-work", str(tree))
    worktree = Repo(tree)
    worktree.change("b-work")
    assert guard.edit_decision(tree, "README.md", "b-work") == guard.ALLOW
    assert guard.edit_decision(tree, str(bare / "config"), "b-work").rule == guard.TAMPER_RULE


def test_a_sibling_worktree_inside_a_bare_repository_isn_t_its_git_directory(
    make_repo: Callable[[], Repo], tmp_path: Path
) -> None:
    """The usual bare layout, repo.git/<branch>: an edit from one worktree into another is an edit
    outside this one, as before, while the git files around them are still refused."""
    source = make_repo()
    bare = tmp_path / "bare.git"
    git(tmp_path, "clone", "-q", "--bare", str(source.path), str(bare))
    git(bare, "worktree", "add", "-q", "-b", "a-work", str(bare / "a-work"))
    git(bare, "worktree", "add", "-q", "-b", "b-work", str(bare / "b-work"))
    here = bare / "a-work"
    assert guard.edit_decision(here, str(bare / "b-work" / "README.md"), "a-work") == guard.ALLOW
    git_files = (bare / "config", bare / "worktrees" / "b-work" / "HEAD", bare / "b-work" / ".git")
    for target in git_files:
        assert guard.edit_decision(here, str(target), "a-work").rule == guard.TAMPER_RULE, target


def test_an_edit_decision_outside_a_git_repository_doesn_t_crash(tmp_path: Path) -> None:
    assert guard.edit_decision(tmp_path, str(tmp_path.parent / "notes.md"), None) == guard.ALLOW


# override-worktree-check-limit-535: the second review's findings (design D9, D11)


def write_payload(path: Path, cwd: Path) -> dict[str, object]:
    return {"tool_name": "Write", "tool_input": {"file_path": str(path)}, "cwd": str(cwd)}


def denied(payload: dict[str, object]) -> str:
    import io

    out = io.StringIO()
    guard.run_claude_pre_tool_use(payload, stdout=out)
    return out.getvalue()


def test_an_edit_of_override_files_from_inside_a_git_directory_is_tampering(
    make_repo: Callable[[], Repo],
) -> None:
    """From inside .git there's no work tree to look the repository up from."""
    repo = make_repo()
    git_dir = repo.path / ".git"
    reason = denied(write_payload(git_dir / guard.GUARD_DIR / "override.json", git_dir))
    assert guard.TAMPER_RULE in reason


@pytest.mark.parametrize("name", [guard.GUARD_DIR, guard.GUARD_DIR.upper()])
def test_an_edit_of_another_repository_s_override_files_is_tampering(
    make_repo: Callable[[], Repo], name: str
) -> None:
    here, there = make_repo(), make_repo()
    target = there.path / ".git" / name / "override.json"
    assert guard.TAMPER_RULE in denied(write_payload(target, here.path))


def test_an_ordinary_edit_isn_t_mistaken_for_one_of_the_override_files(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change("add-thing")
    repo.switch("add-thing")
    assert denied(write_payload(repo.path / "guard-notes.md", repo.path)) == ""


def test_a_grant_is_for_the_worktree_the_person_is_in_whatever_claude_project_dir_names(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    other = add_worktree(repo, "a-work")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "guard.py"), "override", "commit-checks", "--reason", "x"],
        cwd=other.path,
        capture_output=True,
        text=True,
        check=False,
        env={**clean_env(), "CLAUDE_PROJECT_DIR": str(repo.path)},
    )
    assert result.returncode == 0, result.stderr
    assert (own_override_dir(other) / "override.json").is_file()
    assert not (override_dir(repo) / "override.json").exists()


def test_one_commit_checks_override_excuses_an_unstaged_edit_through_both_hooks(
    make_repo: Callable[[], Repo],
) -> None:
    """#606's review: an override must be used once, not spent in pre-commit and then refused
    again in commit-msg (cheap-rules-and-comment-scope design D1)."""
    repo = make_repo()
    repo.write("a.txt", "a\n")
    repo.write("b.txt", "b\n")
    repo.hooks_on()
    repo.change("add-thing")
    repo.switch("add-thing")
    assert repo.commit("docs(openspec): propose add-thing").returncode == 0
    repo.write("a.txt", "a, changed\n")
    repo.write("b.txt", "b, changed\n")
    assert grant(repo, "commit-checks", "--reason", "b.txt is another edit").returncode == 0
    result = repo.commit("fix: change a", "a.txt")
    assert result.returncode == 0, result.stderr
    [entry] = log_lines(repo)
    assert entry["allowed"] == "commit on add-thing"
