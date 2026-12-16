"""Rule: skills-scope, an OpenSpec repository's openspec/config.yaml says skillsScope: project
(spec: guard-delivery; skill-links-strict design D2-D4). Read from the head commit's tree."""

from collections.abc import Callable

import pytest
from conftest import Repo, git

import guard

CONFIG = "openspec/config.yaml"
FIX = "skillsScope: project"


def config(repo: Repo, text: str) -> str:
    repo.write(CONFIG, text)
    git(repo.path, "add", CONFIG)
    git(repo.path, "commit", "-q", "--no-verify", "-m", "chore: config")
    return repo.head()


def judge(repo: Repo) -> guard.Decision:
    return guard.skills_scope(repo.path, repo.head())


@pytest.fixture
def repo(make_repo: Callable[[], Repo]) -> Repo:
    return make_repo()


def test_the_setting_passes(repo: Repo) -> None:
    config(repo, "schema: spec-driven\nskillsScope: project\n")
    assert not judge(repo).refused


@pytest.mark.parametrize(
    "line",
    [
        'skillsScope: "project"',
        "skillsScope: 'project'",
        "skillsScope:   project   # where OpenSpec keeps its skills",
        "skillsScope : project",
        "skillsScope: project\r",
    ],
)
def test_spellings_yaml_reads_as_project_pass(repo: Repo, line: str) -> None:
    config(repo, f"schema: spec-driven\n{line}\n")
    assert not judge(repo).refused, judge(repo).text()


def test_a_missing_setting_fails_naming_the_file_and_the_line(repo: Repo) -> None:
    config(repo, "schema: spec-driven\n")
    decision = judge(repo)
    assert decision.rule == "skills-scope"
    assert f"{CONFIG} has no top-level skillsScope" in decision.problem
    assert FIX in decision.fix
    assert CONFIG in decision.fix


def test_an_indented_setting_isnt_top_level(repo: Repo) -> None:
    config(repo, "schema: spec-driven\ncontext: |\n  skillsScope: project\n")
    decision = judge(repo)
    assert decision.rule == "skills-scope"
    assert "has no top-level skillsScope" in decision.problem


def test_a_commented_out_setting_isnt_a_setting(repo: Repo) -> None:
    config(repo, "schema: spec-driven\n# skillsScope: project\n")
    assert "has no top-level skillsScope" in judge(repo).problem


def test_another_scope_fails_naming_the_value(repo: Repo) -> None:
    config(repo, "skillsScope: global\n")
    decision = judge(repo)
    assert decision.rule == "skills-scope"
    assert f"{CONFIG} sets skillsScope to 'global', not 'project'" in decision.problem
    assert FIX in decision.fix


@pytest.mark.parametrize("value", ["", '""', "Project", "project-wide", "'project\""])
def test_anything_but_project_fails(repo: Repo, value: str) -> None:
    config(repo, f"skillsScope: {value}\n")
    assert judge(repo).rule == "skills-scope"


def test_the_setting_twice_fails_even_when_both_agree(repo: Repo) -> None:
    config(repo, "skillsScope: project\nschema: spec-driven\nskillsScope: project\n")
    decision = judge(repo)
    assert decision.rule == "skills-scope"
    assert f"{CONFIG} sets skillsScope 2 times" in decision.problem


def test_no_config_file_fails_naming_it(repo: Repo) -> None:
    repo.write("openspec/specs/thing/spec.md", "# thing\n")
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "--no-verify", "-m", "chore: specs")
    decision = judge(repo)
    assert decision.rule == "skills-scope"
    assert f"{CONFIG} is missing" in decision.problem
    assert FIX in decision.fix


def test_a_repository_without_openspec_passes(repo: Repo) -> None:
    assert not judge(repo).refused


def test_the_head_commit_is_judged_not_the_working_tree(repo: Repo) -> None:
    config(repo, "schema: spec-driven\n")
    repo.write(CONFIG, "schema: spec-driven\nskillsScope: project\n")
    assert judge(repo).rule == "skills-scope"


def test_the_ci_entry_fails_on_a_missing_setting(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    base = repo.head()
    head = config(repo, "schema: spec-driven\n")
    code = guard.run_ci_entry(repo.path, base, head, "add-thing")
    assert code == 1
    err = capsys.readouterr().err
    assert "guard: skills-scope: " in err
    assert f"{CONFIG} has no top-level skillsScope" in err


def test_this_repositorys_config_says_project() -> None:
    from conftest import REPO

    decision = guard.skills_scope(REPO, "HEAD")
    assert not decision.refused, decision.text()
