"""The out-of-band records that name every managed repository name exactly the repositories
tofu/repositories.tf manages and protects, so a new repository must be declared in them once it has
a ruleset on main, and can't be before: it may not exist on GitHub yet (spec: repositories;
repository-features design D4, D4a; claude-plugins-repo design D7; create-workspace-repo design
D2)."""

import json
from typing import Any

import pytest

import oob
import tofu_text

pytestmark = [pytest.mark.oob, pytest.mark.tofu]

# Records with an entry for every protected repository.
EVERY = ("private-vulnerability-reporting", "repository-features", "code-security")


def repositories_tf() -> str:
    return tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")


def read(name: str) -> Any:  # noqa: ANN401
    return json.loads((oob.OOB / f"{name}.json").read_text(encoding="utf-8"))


def named() -> dict[str, set[str]]:
    """Each record in EVERY mapped to the repositories it names."""
    records = {name: read(name) for name in EVERY}
    records["code-security"] = records["code-security"]["repositories"]
    return {name: {entry["repository"] for entry in record} for name, record in records.items()}


def problems(records: dict[str, set[str]], protected: set[str]) -> list[str]:
    """Each protected repository a record leaves out, and each it names that isn't protected."""
    return [
        f"{repository}: {fault} oob/{name}.json"
        for name, listed in sorted(records.items())
        for fault, repositories in (
            ("protected, but not in", protected - listed),
            ("not managed and protected in tofu/repositories.tf, but in", listed - protected),
        )
        for repository in sorted(repositories)
    ]


def test_each_record_names_exactly_the_protected_repositories() -> None:
    assert problems(named(), tofu_text.protected_repositories(repositories_tf())) == []


def test_a_protected_repository_a_record_leaves_out_is_named() -> None:
    assert problems({"code-security": {"a"}}, {"a", "b"}) == [
        "b: protected, but not in oob/code-security.json"
    ]


def test_an_unprotected_repository_a_record_names_is_named() -> None:
    text = (
        'module "repo_a" {\n  name = "a"\n}\n'
        'module "repo_new" {\n  name         = "new"\n  main_ruleset = "none"\n}\n'
    )
    protected = tofu_text.protected_repositories(text)
    assert problems({"code-security": {"a", "new"}}, protected) == [
        "new: not managed and protected in tofu/repositories.tf, but in oob/code-security.json"
    ]


def test_the_board_is_linked_to_no_unprotected_repository() -> None:
    linked = {repository for project in read("projects") for repository in project["repositories"]}
    assert linked <= tofu_text.protected_repositories(repositories_tf())


def test_every_record_of_private_vulnerability_reporting_has_it_on() -> None:
    assert all(entry["enabled"] is True for entry in read("private-vulnerability-reporting"))


def test_only_github_declares_pull_requests_off_and_none_declares_sponsorships() -> None:
    declared = read("repository-features")
    assert {d["repository"] for d in declared if not d["hasPullRequestsEnabled"]} == {".github"}
    assert all(d["hasSponsorshipsEnabled"] is False for d in declared)


def test_the_managed_repositories_are_the_orgs_active_ones() -> None:
    assert set(tofu_text.main_rulesets(repositories_tf())) == {
        "troupe",
        ".github",
        "infrastructure",
        "website",
        "claude-plugins",
        "workspace",
    }
