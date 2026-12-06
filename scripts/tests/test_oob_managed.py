"""The out-of-band records that name every managed repository name exactly the repositories
tofu/repositories.tf manages, so a new repository must be declared in them too (spec:
repositories; repository-features design D4, D4a; claude-plugins-repo design D7)."""

import json

import pytest

import oob
import tofu_text

pytestmark = [pytest.mark.oob, pytest.mark.tofu]


def managed_repositories() -> set[str]:
    """Every repository tofu/repositories.tf manages, by name."""
    text = tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")
    names = set(tofu_text.module_names(text).values())
    assert names, "no managed repositories found in tofu/repositories.tf"
    return names


def test_every_managed_repository_declares_private_vulnerability_reporting_on() -> None:
    declared = json.loads((oob.OOB / "private-vulnerability-reporting.json").read_text())
    assert sorted(declared, key=lambda d: d["repository"]) == [
        {"repository": r, "enabled": True} for r in sorted(managed_repositories())
    ]


def test_only_github_declares_pull_requests_off_and_none_declares_sponsorships() -> None:
    declared = json.loads((oob.OOB / "repository-features.json").read_text())
    assert {d["repository"]: d["hasPullRequestsEnabled"] for d in declared} == {
        r: r != ".github" for r in managed_repositories()
    }
    assert all(d["hasSponsorshipsEnabled"] is False for d in declared)


def test_the_managed_repositories_include_claude_plugins() -> None:
    assert {"troupe", ".github", "infrastructure", "website", "claude-plugins"} == (
        managed_repositories()
    )
