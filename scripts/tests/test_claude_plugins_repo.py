"""claude-plugins, the org's Claude Code plugin marketplace, is declared and adopted like the other
repositories that take pull requests (spec: repositories, rulesets; claude-plugins-repo design D1 to
D5). These read the HCL as text, as the other declaration tests do: a plan needs the App's key."""

import json
import re

import pytest
from conftest import REPO

pytestmark = pytest.mark.tofu

TOFU = REPO / "tofu"

# The resources GitHub already holds once the owner has created the repository, each adopted rather
# than created. Its ruleset and milestones don't exist yet, so the apply creates them (design D1).
ADOPTED = (
    "github_repository.this",
    "github_issue_labels.this",
    "github_repository_vulnerability_alerts.this",
    "github_repository_dependabot_security_updates.this",
    "github_actions_repository_permissions.this",
)


def module_block(text: str, name: str) -> str:
    """The body of a top-level module block, or an empty string if it isn't declared."""
    found = re.search(rf'^module "{name}" \{{\n(.*?)^\}}', text, re.S | re.M)
    return found.group(1) if found else ""


def setting(body: str, name: str) -> str | None:
    """A module argument's value as written, or None if the module leaves it to the default."""
    found = re.search(rf"^\s*{name}\s*=\s*(.+?)\s*$", body, re.M)
    return found.group(1) if found else None


def body() -> str:
    text = (TOFU / "repositories.tf").read_text(encoding="utf-8")
    found = module_block(text, "repo_claude_plugins")
    assert found, "tofu/repositories.tf doesn't declare repo_claude_plugins"
    return found


def test_it_is_declared_by_its_name() -> None:
    assert setting(body(), "name") == '"claude-plugins"'


def test_discussions_stay_off_and_issues_and_actions_on() -> None:
    declared = body()
    # The module's defaults: discussions off, issues and Actions on (spec: repositories).
    assert setting(declared, "has_discussions") in (None, "false")
    assert setting(declared, "has_issues") in (None, "true")
    assert setting(declared, "actions_enabled") in (None, "true")


def test_projects_are_on_so_the_board_shows() -> None:
    assert setting(body(), "has_projects") == "true"


def test_main_takes_pull_requests_through_a_queue_with_the_default_limits() -> None:
    declared = body()
    assert setting(declared, "main_ruleset") in (None, '"pull-request"')
    assert setting(declared, "merge_queue") == "true"
    # website's limits, the module's defaults: 5 entries at once, a 60-minute wait (design D4).
    assert setting(declared, "merge_queue_builds") is None
    assert setting(declared, "merge_queue_check_timeout_minutes") is None


def test_the_app_may_push_so_the_guard_can_be_delivered_later() -> None:
    assert setting(body(), "app_bypass_id") == "local.infrastructure_app_id"


def test_it_requires_its_check_the_guard_the_review_and_dco_each_from_its_app() -> None:
    """Once it receives the guard, claude-plugins is governed like troupe (govern-claude-plugins
    design D3): its CI's `check`, the guard and the review from GitHub Actions, and DCO from dco."""
    assert setting(body(), "required_checks") == 'local.checks_for["claude-plugins"]'
    checks = json.loads((TOFU / "required-checks.json").read_text(encoding="utf-8"))
    assert checks["claude-plugins"] == [
        {"context": "check", "app": "github-actions"},
        {"context": "guard (workflow rules)", "app": "github-actions"},
        {"context": "claude review completed", "app": "github-actions"},
        {"context": "DCO", "app": "dco"},
    ]


def imported(text: str) -> dict[str, str]:
    """Each import block's address mapped to its id."""
    return dict(re.findall(r'import \{\s*to\s*=\s*(\S+)\s*id\s*=\s*"([^"]+)"\s*\}', text))


def test_what_github_already_holds_is_adopted_not_created() -> None:
    blocks = imported((TOFU / "imports.tf").read_text(encoding="utf-8"))
    for resource in ADOPTED:
        assert blocks.get(f"module.repo_claude_plugins.{resource}") == "claude-plugins", resource


def test_its_ruleset_is_created_not_imported() -> None:
    blocks = imported((TOFU / "imports.tf").read_text(encoding="utf-8"))
    ruleset = "module.repo_claude_plugins.github_repository_ruleset"
    assert not [address for address in blocks if address.startswith(ruleset)]


def test_an_import_block_with_another_id_is_read_as_written() -> None:
    text = 'import {\n  to = module.repo_claude_plugins.github_repository.this\n  id = "other"\n}\n'
    assert imported(text) == {"module.repo_claude_plugins.github_repository.this": "other"}


def test_a_setting_left_to_the_default_reads_as_none() -> None:
    assert setting('  name = "x"\n', "merge_queue") is None
    assert setting("  merge_queue = true\n", "merge_queue") == "true"
