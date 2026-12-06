"""tofu-pr-plan.yml plans pull requests from main's copy of itself (spec: ci-apply; plan-pr-members
design D1-D4): one trigger, pull_request_target; a routing job with no environment or secrets that
runs only main's code; and `plan (pull request)` in the routed environment, falling back to the one
the owner approves, on the commit the route read.

Each check is a function returning the problems it finds, so the tests can also show that each one
fails when its property is broken."""

import copy
import re
from collections.abc import Callable
from typing import Any

import pytest
import yaml
from conftest import REPO
from test_tofu_merge_group import evaluate, tofu

WORKFLOW = REPO / ".github" / "workflows" / "tofu-pr-plan.yml"
PULL_REQUEST_TYPES = ["opened", "synchronize", "reopened", "ready_for_review"]
SECRET = re.compile(r"secrets\.")


def workflow() -> dict[Any, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def runs(job: dict[str, Any]) -> str:
    return "\n".join(str(step.get("run", "")) for step in job.get("steps", []))


def trigger_problems(w: dict[Any, Any]) -> list[str]:
    on = w[True]  # YAML 1.1 reads `on` as true
    found = []
    if list(on) != ["pull_request_target"]:
        found.append(f"triggers are {list(on)!r}: the event policy allows pull_request_target only")
    if (on.get("pull_request_target") or {}).get("types") != PULL_REQUEST_TYPES:
        found.append("pull_request_target doesn't take the ready_for_review types")
    return found


def route_problems(w: dict[Any, Any]) -> list[str]:
    route = w["jobs"]["route"]
    found = []
    if route.get("name") != "does it need a plan?":
        found.append("the routing job's name changed")
    if "environment" in route:
        found.append("the routing job has an environment")
    if SECRET.search(yaml.safe_dump(route)):
        found.append("the routing job reads a secret")
    if route.get("permissions") != {"contents": "read"}:
        found.append(f"the routing job's permissions are {route.get('permissions')!r}")
    for step in route["steps"]:
        uses = str(step.get("uses", ""))
        if uses.startswith("actions/checkout") and (step.get("with") or {}).get("ref"):
            found.append("the routing job checks out something other than main")
    text = runs(route)
    merge: dict[str, Any] = next((st for st in route["steps"] if st.get("id") == "merge"), {})
    if (
        "merge^2" not in str(merge.get("run", ""))
        or (merge.get("env") or {}).get("HEAD_SHA") != "${{ github.event.pull_request.head.sha }}"
    ):
        found.append("the fetch doesn't wait for the merge commit on this push's head")
    if "scripts/plan_route.py" not in text:
        found.append("the routing job doesn't run plan_route.py")
    # It may fetch the merge commit, but runs nothing from it: no checkout of it, no script from it.
    if re.search(r"git (checkout|switch|worktree)", text):
        found.append("the routing job puts the pull request's files in the working tree")
    return found


def plan_problems(w: dict[Any, Any]) -> list[str]:
    plan = w["jobs"]["plan"]
    found = []
    if plan.get("name") != "plan (pull request)":
        found.append("the plan job isn't named `plan (pull request)`, the required check")
    env = plan.get("environment") or {}
    if env.get("name") != "${{ needs.route.outputs.environment || 'plan-pr' }}":
        found.append(f"the plan's environment is {env.get('name')!r}, not the route's or plan-pr")
    if plan.get("permissions") != {"contents": "read", "pull-requests": "write"}:
        found.append(f"the plan's permissions are {plan.get('permissions')!r}")
    checkout = next(
        s for s in plan["steps"] if str(s.get("uses", "")).startswith("actions/checkout")
    )
    ref = str((checkout.get("with") or {}).get("ref", ""))
    if not ref.startswith("${{ needs.route.outputs.sha ||") or "refs/pull/{0}/merge" not in ref:
        found.append(f"the plan checks out {ref!r}, not the route's commit or the merge ref")
    names = [str(st.get("name", st.get("uses", ""))) for st in plan["steps"]]
    head_check: dict[str, Any] = next(
        (st for st in plan["steps"] if st.get("name") == "The commit is on this push's head"), {}
    )
    if (
        "The commit is on this push's head" not in names
        or names.index("The commit is on this push's head") != names.index(checkout["uses"]) + 1
        or (head_check.get("env") or {}).get("HEAD_SHA")
        != "${{ github.event.pull_request.head.sha }}"
        or "exit 1" not in str(head_check.get("run", ""))
    ):
        found.append("the plan doesn't check, right after checkout, that it's on this push's head")
    if plan.get("env", {}).get("MEMBER_ROUTE") != (
        "${{ needs.route.outputs.environment == 'plan-pr-member' }}"
    ):
        found.append("MEMBER_ROUTE isn't read from the route")
    text = runs(plan)
    if '"$MEMBER_ROUTE" = "true"' not in text or "-lockfile=readonly" not in text:
        found.append("the member route doesn't initialise with the lock read-only")
    if (
        "exit 1"
        not in next(s for s in plan["steps"] if s.get("name") == "Secrets available?")["run"]
    ):
        found.append("missing secrets don't fail the plan")
    return found


def cache_problems(w: dict[Any, Any]) -> list[str]:
    return [
        f"{job_id}: setup-uv caches"
        for job_id, job in w["jobs"].items()
        for step in job["steps"]
        if str(step.get("uses", "")).startswith("astral-sh/setup-uv")
        and (step.get("with") or {}).get("enable-cache") is not False
    ]


CHECKS: list[Callable[[dict[Any, Any]], list[str]]] = [
    trigger_problems,
    route_problems,
    plan_problems,
    cache_problems,
]


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_the_workflow_has_each_property(check: Callable[[dict[Any, Any]], list[str]]) -> None:
    assert check(workflow()) == []


BREAKS: list[tuple[Callable[[dict[Any, Any]], None], Callable[[dict[Any, Any]], list[str]]]] = [
    (lambda w: w[True].update({"pull_request": None}), trigger_problems),
    (lambda w: w[True]["pull_request_target"].update({"types": ["opened"]}), trigger_problems),
    (lambda w: w["jobs"]["route"].update({"environment": "plan-pr"}), route_problems),
    (
        lambda w: w["jobs"]["route"]["steps"].append({"run": "echo ${{ secrets.X }}"}),
        route_problems,
    ),
    (lambda w: w["jobs"]["route"].update({"permissions": "write-all"}), route_problems),
    (
        lambda w: w["jobs"]["route"]["steps"][0].update({"with": {"ref": "refs/pull/1/merge"}}),
        route_problems,
    ),
    (
        lambda w: w["jobs"]["route"]["steps"].append({"run": "git checkout FETCH_HEAD"}),
        route_problems,
    ),
    (
        lambda w: next(s for s in w["jobs"]["route"]["steps"] if s.get("id") == "merge")["env"].pop(
            "HEAD_SHA"
        ),
        route_problems,
    ),
    (
        lambda w: w["jobs"]["plan"]["steps"].remove(
            next(
                s
                for s in w["jobs"]["plan"]["steps"]
                if s.get("name") == "The commit is on this push's head"
            )
        ),
        plan_problems,
    ),
    (lambda w: w["jobs"]["plan"].update({"name": "plan"}), plan_problems),
    (
        lambda w: w["jobs"]["plan"].update({"environment": {"name": "plan-pr-member"}}),
        plan_problems,
    ),
    (
        lambda w: w["jobs"]["plan"].update(
            {"environment": {"name": "${{ needs.route.outputs.environment }}"}}
        ),
        plan_problems,
    ),
    (lambda w: w["jobs"]["plan"]["permissions"].update({"contents": "write"}), plan_problems),
    (
        lambda w: next(
            s for s in w["jobs"]["plan"]["steps"] if "checkout" in str(s.get("uses", ""))
        ).update({"with": {}}),
        plan_problems,
    ),
    (
        lambda w: next(s for s in w["jobs"]["plan"]["steps"] if s.get("name") == "Plan").update(
            {"run": "tofu init"}
        ),
        plan_problems,
    ),
    (
        lambda w: next(
            s for s in w["jobs"]["plan"]["steps"] if s.get("name") == "Secrets available?"
        ).update({"run": "echo none"}),
        plan_problems,
    ),
    (
        lambda w: next(
            s for s in w["jobs"]["plan"]["steps"] if "setup-uv" in str(s.get("uses", ""))
        ).update({"with": {}}),
        cache_problems,
    ),
]


@pytest.mark.parametrize("index", range(len(BREAKS)))
def test_each_check_fails_when_its_property_is_broken(index: int) -> None:
    breaks, check = BREAKS[index]
    broken = copy.deepcopy(workflow())
    breaks(broken)
    assert check(broken) != []


# The conditions, evaluated as GitHub does.


def test_a_route_that_found_nothing_to_plan_skips_the_plan() -> None:
    condition = workflow()["jobs"]["plan"]["if"]
    assert not evaluate(
        condition, {"needs.route.result": "success", "needs.route.outputs.plan": "false"}
    )


def test_a_route_that_found_something_to_plan_runs_the_plan() -> None:
    condition = workflow()["jobs"]["plan"]["if"]
    assert evaluate(
        condition, {"needs.route.result": "success", "needs.route.outputs.plan": "true"}
    )


def test_a_failed_route_still_plans_in_the_owner_s_environment() -> None:
    plan = workflow()["jobs"]["plan"]
    assert evaluate(plan["if"], {"needs.route.result": "failure"})
    assert evaluate(plan["environment"]["name"], {}) == "plan-pr"
    member = {"needs.route.outputs.environment": "plan-pr-member"}
    assert evaluate(plan["environment"]["name"], member) == "plan-pr-member"


def test_the_opentofu_version_matches_tofu_yml() -> None:
    assert workflow()["env"]["OPENTOFU_VERSION"] == tofu()["env"]["OPENTOFU_VERSION"]


def test_the_plan_steps_match_tofu_yml_s_pr_plan_after_checkout() -> None:
    """Until step 2 removes tofu.yml's pr-plan, both plan the same way: the steps that follow the
    toolchain, by name and command, are the same in each (design D2)."""

    def tail(job: dict[str, Any]) -> list[tuple[str, str]]:
        named = [
            (str(s.get("name", s.get("uses", ""))), str(s.get("run", ""))) for s in job["steps"]
        ]
        start = next(i for i, (name, _) in enumerate(named) if name == "The plan holds no key")
        return named[start:]

    assert tail(workflow()["jobs"]["plan"]) == tail(tofu()["jobs"]["pr-plan"])
