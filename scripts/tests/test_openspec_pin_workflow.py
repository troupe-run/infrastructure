"""openspec-pin.yml compares the OpenSpec pin with npm weekly and keeps one issue, and only its
board job holds the board App's key (spec: dependency-updates; openspec-2-4-1 design D1).
"""

from typing import Any

import yaml
from conftest import REPO

WORKFLOW = REPO / ".github" / "workflows" / "openspec-pin.yml"


def workflow() -> dict[Any, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def triggers() -> dict[str, Any]:
    # YAML 1.1 reads the key `on` as True.
    loaded = workflow()
    value = loaded["on"] if "on" in loaded else loaded[True]
    assert isinstance(value, dict)
    return value


def test_it_runs_every_monday_and_by_hand_and_never_on_a_pull_request() -> None:
    assert triggers()["schedule"] == [{"cron": "41 5 * * 1"}]
    assert "workflow_dispatch" in triggers()
    assert set(triggers()) == {"schedule", "workflow_dispatch"}


def test_the_check_job_can_write_issues_and_nothing_else() -> None:
    assert workflow()["permissions"] == {}
    check = workflow()["jobs"]["check"]
    assert check["permissions"] == {"contents": "read", "issues": "write"}
    assert "environment" not in check
    step = next(s for s in check["steps"] if s.get("id") == "check")
    assert step["run"].startswith(
        "uv run --no-config --no-project --python 3.15 scripts/openspec_pin.py "
    )
    assert '--github-output "$GITHUB_OUTPUT"' in step["run"]
    assert step["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert check["outputs"] == {"issue-url": "${{ steps.check.outputs.issue-url }}"}


def test_only_the_board_job_holds_the_board_apps_key() -> None:
    board = workflow()["jobs"]["board"]
    assert board["environment"]["name"] == "board"
    assert board["permissions"] == {}
    assert board["needs"] == "check"
    assert "needs.check.outputs.issue-url != ''" in board["if"]
    text = WORKFLOW.read_text(encoding="utf-8")
    assert text.count("secrets.BOARD_APP_PRIVATE_KEY") == 1


def test_the_board_job_checks_the_url_it_is_handed() -> None:
    run = workflow()["jobs"]["board"]["steps"][-1]["run"]
    assert r"^https://github\.com/troupe-run/infrastructure/issues/[0-9]+$" in run
    assert run.strip().endswith('gh project item-add 1 --owner troupe-run --url "$ISSUE_URL"')


def test_every_action_is_pinned_by_full_sha() -> None:
    for job in workflow()["jobs"].values():
        for step in job["steps"]:
            if "uses" in step:
                ref = step["uses"].split("@", 1)[1]
                assert len(ref) == 40, step["uses"]
                assert all(c in "0123456789abcdef" for c in ref), step["uses"]
