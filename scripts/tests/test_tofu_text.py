"""scripts/tofu_text.py reads values from the OpenTofu configuration's text."""

import re

import pytest

import tofu_text

REPOSITORIES = (
    'module "repo_troupe" {\n  source = "./x"\n  name   = "troupe"\n}\n'
    'module "repo_github" {\n  source = "./x"\n  name   = ".github"\n}\n'
)


def test_guard_files_reads_the_list_in_order() -> None:
    text = 'guard_files = toset([\n  "scripts/guard.py",\n  # a note\n  ".githooks/pre-commit",\n])'
    assert tofu_text.guard_files(text) == ["scripts/guard.py", ".githooks/pre-commit"]


def test_guard_files_in_another_shape_is_named() -> None:
    with pytest.raises(tofu_text.ShapeError, match="guard_files isn't toset"):
        tofu_text.guard_files('guard_files = ["scripts/guard.py"]')


def test_the_mutation_report_files_are_read_apart_and_delivered_files_are_both() -> None:
    text = (
        'guard_files = toset([\n  "scripts/guard.py",\n])\n'
        'mutation_report_files = toset([\n  ".github/workflows/mutation-pr.yml",\n])\n'
    )
    assert tofu_text.mutation_report_files(text) == [".github/workflows/mutation-pr.yml"]
    assert tofu_text.delivered_files(text) == [
        "scripts/guard.py",
        ".github/workflows/mutation-pr.yml",
    ]


def test_mutation_report_files_in_another_shape_is_named() -> None:
    with pytest.raises(tofu_text.ShapeError, match="mutation_report_files isn't toset"):
        tofu_text.mutation_report_files('guard_files = toset([\n  "a",\n])')


def test_guard_targets_reads_each_module_by_its_repositorys_name() -> None:
    text = "guard_targets = toset([module.repo_troupe.name, module.repo_github.name])"
    assert tofu_text.guard_targets(text, REPOSITORIES) == [".github", "troupe"]


def test_a_guard_target_with_no_module_is_named() -> None:
    text = "guard_targets = toset([module.repo_website.name])"
    with pytest.raises(tofu_text.ShapeError, match="repo_website"):
        tofu_text.guard_targets(text, REPOSITORIES)


@pytest.mark.tofu
def test_the_configurations_guard_targets_are_troupe_website_and_claude_plugins() -> None:
    targets = tofu_text.guard_targets(
        tofu_text.GUARD_DELIVERY_TF.read_text(encoding="utf-8"),
        tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8"),
    )
    assert targets == ["claude-plugins", "troupe", "website"]


def module(name: str, *settings: str) -> str:
    lines = "".join(f"  {setting}\n" for setting in settings)
    return f'module "repo_{name}" {{\n  source = "./x"\n  name   = "{name}"\n{lines}}}\n'


def test_a_repository_is_protected_unless_its_main_ruleset_is_none() -> None:
    text = (
        module("a")
        + module("b", 'main_ruleset  = "app-only"')
        + module("c", 'main_ruleset = "none"')
        + module("d", 'main_ruleset = "pull-request"')
    )
    assert tofu_text.protected_repositories(text) == {"a", "b", "d"}
    assert tofu_text.unprotected_repositories(text) == {"c"}


def test_only_a_pull_request_ruleset_takes_pull_requests() -> None:
    text = (
        module("a")
        + module("b", 'main_ruleset = "app-only"')
        + module("c", 'main_ruleset = "none"')
        + module("d", 'main_ruleset = "pull-request"')
    )
    assert tofu_text.pull_request_repositories(text) == {"a", "d"}


def test_module_settings_reads_each_argument_as_written_and_leaves_out_what_isnt_set() -> None:
    text = module("a", "has_projects    = true", 'homepage = "https://x"', "# merge_queue = true")
    assert tofu_text.module_settings(text + module("b")) == {
        "a": {
            "source": '"./x"',
            "name": '"a"',
            "has_projects": "true",
            "homepage": '"https://x"',
        },
        "b": {"source": '"./x"', "name": '"b"'},
    }


def test_a_commented_out_main_ruleset_is_not_read() -> None:
    text = module("a", '# main_ruleset = "none" until its first push')
    assert tofu_text.protected_repositories(text) == {"a"}


@pytest.mark.parametrize("value", ['"none "', "var.ruleset", '"open"', "none"])
def test_a_main_ruleset_it_does_not_know_is_named(value: str) -> None:
    with pytest.raises(tofu_text.ShapeError, match="repo_a's main_ruleset is"):
        tofu_text.main_rulesets(module("a", f"main_ruleset = {value}"))


def test_a_module_with_no_quoted_name_is_named() -> None:
    with pytest.raises(tofu_text.ShapeError, match="repo_a has no quoted name"):
        tofu_text.main_rulesets('module "repo_a" {\n  name = local.x\n}\n')


def test_no_repository_modules_is_an_error_not_an_empty_answer() -> None:
    with pytest.raises(tofu_text.ShapeError, match="no module"):
        tofu_text.main_rulesets("locals {}\n")


@pytest.mark.tofu
def test_the_rulesets_it_knows_are_the_modules() -> None:
    text = (tofu_text.REPO / "tofu" / "modules" / "repository" / "variables.tf").read_text("utf-8")
    block = re.search(r'variable "main_ruleset" \{(.*?)\n\}', text, re.S)
    assert block is not None
    default = re.search(r'default\s*=\s*"([^"]+)"', block.group(1))
    allowed = re.search(r"contains\(\[(.*?)\]", block.group(1))
    assert default is not None
    assert allowed is not None
    assert default.group(1) == tofu_text.DEFAULT_RULESET
    assert re.findall(r'"([^"]+)"', allowed.group(1)) == list(tofu_text.RULESETS)
