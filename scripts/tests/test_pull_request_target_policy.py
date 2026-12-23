"""No workflow here triggers on pull_request_target unless an Actions event policy declared in
oob/actions-policies.json allows it, and no delivered workflow triggers on it at all (spec:
guard-delivery, "A delivered workflow never triggers on pull_request_target"; hold-label-relay
design D4).

GitHub blocks the event on a public repository unless a policy allows it. The run then fails at
startup with no jobs and no log, whatever its `if:`s say, and the API says only "a workflow file
issue". troupe's, website's and claude-plugins's label runs failed that way for three weeks before
anyone read the run page (#595). The repositories a delivered file reaches hold no policy, so the
event can't work there at all."""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO

import tofu_text

# It reads the declared policies and the delivery's file lists, so a change to either runs it.
pytestmark = [pytest.mark.oob, pytest.mark.tofu]

WORKFLOWS = REPO / ".github" / "workflows"
POLICIES = REPO / "oob" / "actions-policies.json"
EVENT = "pull_request_target"
FIX = (
    "trigger on pull_request and have a workflow_run listener act on its completed run "
    "(as hold-label.yml does)"
)


def triggers(path: Path) -> Any:  # noqa: ANN401
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    # YAML 1.1 reads the key `on` as true.
    return loaded.get(True, loaded.get("on")) if isinstance(loaded, dict) else None


def names_the_event(on: Any) -> bool:  # noqa: ANN401
    if isinstance(on, str):
        return on == EVENT
    return EVENT in on if isinstance(on, (list, dict)) else False


def allowed(policies: list[dict[str, Any]]) -> set[str]:
    """The workflow paths an active policy lets run on the event."""
    paths: set[str] = set()
    for policy in policies:
        events = {
            event
            for rule in policy.get("rules", [])
            if rule.get("type") == "restrict_action_events"
            for event in rule.get("parameters", {}).get("allowed_events", [])
        }
        if policy.get("enforcement") == "active" and EVENT in events:
            paths |= set(policy.get("conditions", {}).get("workflow_path", {}).get("include", []))
    return paths


def delivered() -> set[str]:
    text = tofu_text.GUARD_DELIVERY_TF.read_text("utf-8")
    return set(tofu_text.guard_files(text)) | set(tofu_text.mutation_report_files(text))


def problems(
    workflows: dict[str, Any], policies: list[dict[str, Any]], delivered: set[str]
) -> list[str]:
    """Each workflow, by its path from the repository's root, that names the event and can't run
    on it."""
    found = []
    permitted = allowed(policies)
    for path, on in sorted(workflows.items()):
        if not names_the_event(on):
            continue
        if path in delivered:
            found.append(
                f"{path} triggers on {EVENT}, but it's delivered, and the repositories it reaches "
                f"hold no Actions event policy, so GitHub fails it at startup there: {FIX}"
            )
        elif path not in permitted:
            found.append(
                f"{path} triggers on {EVENT}, which GitHub won't start without an Actions event "
                f"policy, and {POLICIES.relative_to(REPO)} declares none for it: {FIX}, or declare "
                "a policy for it"
            )
    return found


def repository_workflows() -> dict[str, Any]:
    return {
        str(path.relative_to(REPO)): triggers(path)
        for path in [*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")]
    }


def declared() -> list[dict[str, Any]]:
    loaded = json.loads(POLICIES.read_text(encoding="utf-8"))
    assert isinstance(loaded, list)
    return loaded


PLAN = ".github/workflows/tofu-pr-plan.yml"
RELAY = ".github/workflows/hold-label.yml"
LABELS = {"types": ["labeled", "unlabeled"]}


def test_every_workflow_on_pull_request_target_is_allowed_and_none_is_delivered() -> None:
    assert problems(repository_workflows(), declared(), delivered()) == []


def test_the_pull_request_plan_is_the_one_workflow_found_and_it_passes() -> None:
    """So the check above can't pass by finding nothing."""
    found = [path for path, on in repository_workflows().items() if names_the_event(on)]
    assert found == [PLAN]
    assert PLAN in allowed(declared())


def test_a_workflow_no_policy_names_fails_naming_it_and_the_fix() -> None:
    workflows = {".github/workflows/new.yml": {EVENT: LABELS}}
    (problem,) = problems(workflows, declared(), delivered())
    assert problem.startswith(".github/workflows/new.yml triggers on pull_request_target")
    assert "won't start without an Actions event policy" in problem
    assert FIX in problem


def test_a_delivered_workflow_fails_even_when_a_policy_names_it() -> None:
    policies = [
        {
            "enforcement": "active",
            "conditions": {"workflow_path": {"include": [RELAY], "exclude": []}},
            "rules": [
                {"type": "restrict_action_events", "parameters": {"allowed_events": [EVENT]}}
            ],
        }
    ]
    (problem,) = problems({RELAY: {EVENT: LABELS}}, policies, delivered())
    assert "it's delivered" in problem
    assert FIX in problem


def test_a_policy_that_isn_t_active_or_allows_another_event_allows_nothing() -> None:
    base = declared()[0]
    disabled = {**base, "enforcement": "disabled"}
    other = {
        **base,
        "rules": [{"type": "restrict_action_events", "parameters": {"allowed_events": ["push"]}}],
    }
    assert allowed([disabled]) == set()
    assert allowed([other]) == set()
    assert problems({PLAN: {EVENT: LABELS}}, [disabled, other], set()) != []


def test_the_event_is_found_however_on_names_it() -> None:
    assert names_the_event(EVENT)
    assert names_the_event([EVENT, "push"])
    assert names_the_event({EVENT: None})
    assert not names_the_event({"pull_request": LABELS})
    assert not names_the_event(None)
