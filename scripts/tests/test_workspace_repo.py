"""workspace, the orchestrator's workspace skeleton, is created by OpenTofu, receives nothing from
here, and takes signed-off pull requests (specs: repositories, rulesets; create-workspace-repo
design D1, D4, D5; protect-workspace-repo design D1, D2, D4). These read the HCL as text, as the
other declaration tests do: a plan needs the App's key."""

import json
from typing import Any

import pytest
from conftest import REPO

import delivery_preview
import tofu_text

# dependabot, claude_plugins: the delivery's evaluation reads tofu/dependabot/ and
# tofu/claude-settings/ in OpenTofu's own process, which guard_pytest can't see.
pytestmark = [pytest.mark.tofu, pytest.mark.dependabot, pytest.mark.claude_plugins]

TOFU = REPO / "tofu"
WHY = "workspace receives nothing this repository delivers (owner, 2026-12-28; #695)"


def settings() -> dict[str, str]:
    """workspace's module arguments, as written."""
    text = tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")
    return tofu_text.module_settings(text)["workspace"]


def test_its_features_are_the_owners_choice() -> None:
    declared = settings()
    assert declared["name"] == '"workspace"'
    assert declared["has_projects"] == "true"
    assert declared["actions_enabled"] == "false"
    # The module's defaults: issues on, discussions off.
    assert declared.get("has_issues", "true") == "true"
    assert declared.get("has_discussions", "false") == "false"


def test_its_main_takes_pull_requests_through_a_queue_with_the_default_limits() -> None:
    text = tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")
    assert "workspace" in tofu_text.pull_request_repositories(text)
    declared = settings()
    assert declared["merge_queue"] == "true"
    assert "merge_queue_builds" not in declared
    assert "merge_queue_check_timeout_minutes" not in declared


def test_it_requires_dco_alone() -> None:
    """Actions is off, so a check that a workflow posts could never report there."""
    assert settings()["required_checks"] == 'local.checks_for["workspace"]'
    checks = json.loads((TOFU / "required-checks.json").read_text(encoding="utf-8"))
    assert checks["workspace"] == [{"context": "DCO", "app": "dco"}]


def test_the_contributing_guide_gives_its_licence_and_sign_off() -> None:
    guide = (REPO / "org-profile" / "CONTRIBUTING.md").read_text(encoding="utf-8")
    rows = [line for line in guide.splitlines() if line.startswith("| [workspace](")]
    assert rows == [
        "| [workspace](https://github.com/troupe-run/workspace) | Apache-2.0 | DCO |",
    ]


def test_the_guide_says_it_has_no_openspec_changes_and_no_review() -> None:
    guide = (REPO / "org-profile" / "CONTRIBUTING.md").read_text(encoding="utf-8")
    section = guide.split("## How work flows\n", 1)[1].split("\n## ", 1)[0]
    assert (
        "takes a plain pull request: it has no OpenSpec changes and no Claude review, "
        "and its one required check is DCO."
    ) in " ".join(section.split())


def test_the_app_cant_push_to_its_main() -> None:
    """Only a repository the guard is delivered to names the App as a bypass (spec: rulesets)."""
    assert "app_bypass_id" not in settings()


def test_it_is_created_not_imported() -> None:
    assert "repo_workspace" not in (TOFU / "imports.tf").read_text(encoding="utf-8")


def test_it_isnt_a_guard_target() -> None:
    targets = tofu_text.guard_targets(
        tofu_text.GUARD_DELIVERY_TF.read_text(encoding="utf-8"),
        tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8"),
    )
    assert "workspace" not in targets, WHY


def test_no_delivery_reaches_it() -> None:
    evaluated: dict[str, Any] = delivery_preview.evaluate(REPO)
    reached = {delivery["repository"] for delivery in evaluated["deliveries"].values()}
    assert reached, "no delivery was evaluated"
    assert "workspace" not in reached, WHY
    assert "workspace" not in evaluated["lists"], WHY


@pytest.mark.labels
def test_it_has_no_dependabot_configuration() -> None:
    labels = json.loads((TOFU / "labels" / "dependabot.json").read_text(encoding="utf-8"))
    assert labels["repositories"]["workspace"] == [], WHY
    assert not (TOFU / "dependabot" / "workspace.yml").exists(), WHY
