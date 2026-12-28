"""workspace, the orchestrator's workspace skeleton, is created by OpenTofu and receives nothing
from here (spec: repositories; create-workspace-repo design D1, D4, D5). These read the HCL as text,
as the other declaration tests do: a plan needs the App's key."""

import json
import re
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
    text = (TOFU / "repositories.tf").read_text(encoding="utf-8")
    found = re.search(r'^module "repo_workspace" \{\n(.*?)^\}', text, re.S | re.M)
    assert found, "tofu/repositories.tf doesn't declare repo_workspace"
    return dict(re.findall(r"^  (\w+)\s*=\s*(.+?)\s*$", found.group(1), re.M))


def test_its_features_are_the_owners_choice() -> None:
    declared = settings()
    assert declared["name"] == '"workspace"'
    assert declared["has_projects"] == "true"
    assert declared["actions_enabled"] == "false"
    # The module's defaults: issues on, discussions off.
    assert declared.get("has_issues", "true") == "true"
    assert declared.get("has_discussions", "false") == "false"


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
