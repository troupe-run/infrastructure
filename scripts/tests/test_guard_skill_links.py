"""Rule: skill-links, every skill in .agents/skills/ has its link from .claude/skills/ (spec:
guard-delivery; openspec-2-4-1 design D9, D10).

The links are git symlinks, so the tests write them into the index with git's plumbing (mode 120000
and a blob holding the target) rather than with the file system, which on Windows may not make
symlinks. The rule reads git's tree, so it judges the same on every OS."""

import subprocess
from collections.abc import Callable

import pytest
from conftest import Repo, clean_env, git

import guard

SKILLS = ("openspec-propose", "openspec-explore")


def blob(repo: Repo, text: str) -> str:
    result = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=repo.path,
        input=text,
        capture_output=True,
        text=True,
        check=True,
        env=clean_env(),
    )
    return result.stdout.strip()


def link(repo: Repo, path: str, target: str) -> None:
    """A symlink at path to target, written straight into the index."""
    git(repo.path, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, target)},{path}")


def skill(repo: Repo, name: str, *, linked: bool = True) -> None:
    repo.write(f".agents/skills/{name}/SKILL.md", f"---\nname: {name}\n---\n")
    git(repo.path, "add", f".agents/skills/{name}/SKILL.md")
    if linked:
        link(repo, f".claude/skills/{name}", f"../../.agents/skills/{name}")


def commit(repo: Repo) -> str:
    git(repo.path, "commit", "-q", "--no-verify", "-m", "chore: skills")
    return repo.head()


def judge(repo: Repo, pending: frozenset[str] = frozenset()) -> tuple[guard.Decision, list[str]]:
    notes: list[str] = []
    decision = guard.skill_links(repo.path, repo.head(), pending=pending, notes=notes)
    return decision, notes


@pytest.fixture
def repo(make_repo: Callable[[], Repo]) -> Repo:
    return make_repo()


def test_every_skill_with_its_link_passes(repo: Repo) -> None:
    for name in SKILLS:
        skill(repo, name)
    commit(repo)
    decision, notes = judge(repo)
    assert not decision.refused
    assert notes == []


def test_a_repository_without_skills_passes(repo: Repo) -> None:
    decision, notes = judge(repo)
    assert not decision.refused
    assert notes == []


def test_a_missing_link_fails_naming_the_skill_and_the_link_to_add(repo: Repo) -> None:
    skill(repo, "openspec-propose")
    skill(repo, "openspec-explore", linked=False)
    commit(repo)
    decision, _ = judge(repo)
    assert decision.rule == "skill-links"
    assert "openspec-explore: .claude/skills/openspec-explore is missing" in decision.problem
    assert "openspec-propose" not in decision.problem
    assert (
        "ln -s ../../.agents/skills/openspec-explore .claude/skills/openspec-explore"
        in decision.fix
    )


def test_a_regular_file_holding_the_path_isnt_a_link(repo: Repo) -> None:
    skill(repo, "openspec-explore", linked=False)
    repo.write(".claude/skills/openspec-explore", "../../.agents/skills/openspec-explore")
    git(repo.path, "add", ".claude/skills/openspec-explore")
    commit(repo)
    decision, _ = judge(repo)
    assert decision.rule == "skill-links"
    assert "openspec-explore: .claude/skills/openspec-explore isn't a symlink" in decision.problem


def test_a_copied_folder_isnt_a_link(repo: Repo) -> None:
    skill(repo, "openspec-explore", linked=False)
    repo.write(".claude/skills/openspec-explore/SKILL.md", "---\nname: openspec-explore\n---\n")
    git(repo.path, "add", ".claude/skills/openspec-explore/SKILL.md")
    commit(repo)
    decision, _ = judge(repo)
    assert "openspec-explore: .claude/skills/openspec-explore isn't a symlink" in decision.problem


def test_a_link_to_another_skill_fails_naming_its_target(repo: Repo) -> None:
    skill(repo, "openspec-propose")
    skill(repo, "openspec-explore", linked=False)
    link(repo, ".claude/skills/openspec-explore", "../../.agents/skills/openspec-propose")
    commit(repo)
    decision, _ = judge(repo)
    assert decision.rule == "skill-links"
    assert (
        "openspec-explore: .claude/skills/openspec-explore links to "
        "'../../.agents/skills/openspec-propose', not '../../.agents/skills/openspec-explore'"
    ) in decision.problem


def test_every_fault_is_named_together(repo: Repo) -> None:
    skill(repo, "openspec-propose", linked=False)
    skill(repo, "openspec-explore", linked=False)
    link(repo, ".claude/skills/openspec-explore", "elsewhere")
    commit(repo)
    decision, _ = judge(repo)
    assert "openspec-propose: " in decision.problem
    assert "openspec-explore: " in decision.problem


def test_a_pending_skill_without_its_link_passes_and_says_so(repo: Repo) -> None:
    skill(repo, "openspec-propose")
    skill(repo, "openspec", linked=False)
    commit(repo)
    decision, notes = judge(repo, pending=frozenset({"openspec"}))
    assert not decision.refused
    assert notes == [
        "guard: skill-links: .claude/skills/openspec is pending: it isn't there yet, and is "
        "accepted until it is (SKILL_LINKS_PENDING)."
    ]


def test_a_pending_skill_with_a_wrong_link_still_fails(repo: Repo) -> None:
    skill(repo, "openspec", linked=False)
    link(repo, ".claude/skills/openspec", "../../.agents/skills/openspec-propose")
    commit(repo)
    decision, _ = judge(repo, pending=frozenset({"openspec"}))
    assert decision.rule == "skill-links"
    assert "openspec: .claude/skills/openspec links to" in decision.problem


def test_a_pending_skill_with_its_link_passes_with_no_note(repo: Repo) -> None:
    skill(repo, "openspec")
    commit(repo)
    decision, notes = judge(repo, pending=frozenset({"openspec"}))
    assert not decision.refused
    assert notes == []


def test_only_skill_folders_are_judged(repo: Repo) -> None:
    repo.write(".agents/skills/.openspec-target", "claude own-files\n")
    repo.write(".agents/skills/openspec/references/answers.md", "answers\n")
    git(repo.path, "add", "-A")
    commit(repo)
    decision, _ = judge(repo)
    assert not decision.refused


def test_the_head_commit_is_judged_not_the_working_tree(repo: Repo) -> None:
    skill(repo, "openspec-explore", linked=False)
    commit(repo)
    link(repo, ".claude/skills/openspec-explore", "../../.agents/skills/openspec-explore")
    decision, _ = judge(repo)
    assert decision.rule == "skill-links"


def test_no_skill_is_pending() -> None:
    assert frozenset() == guard.SKILL_LINKS_PENDING


def test_the_routers_missing_link_fails_by_default(repo: Repo) -> None:
    skill(repo, "openspec", linked=False)
    commit(repo)
    notes: list[str] = []
    decision = guard.skill_links(repo.path, repo.head(), notes=notes)
    assert decision.rule == "skill-links"
    assert "openspec: .claude/skills/openspec is missing" in decision.problem
    assert notes == []


def test_the_ci_entry_fails_on_a_missing_link(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.head()
    skill(repo, "openspec-explore", linked=False)
    head = commit(repo)
    code = guard.run_ci_entry(repo.path, base, head, "add-thing")
    assert code == 1
    err = capsys.readouterr().err
    assert "guard: skill-links: " in err
    assert "openspec-explore: .claude/skills/openspec-explore is missing" in err


def test_this_repositorys_skills_all_have_their_links() -> None:
    from conftest import REPO

    notes: list[str] = []
    decision = guard.skill_links(REPO, "HEAD", notes=notes)
    assert not decision.refused, decision.text()
