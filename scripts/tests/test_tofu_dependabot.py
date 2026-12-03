"""tofu.yml on a Dependabot pull request (spec: ci-apply, "A Dependabot pull request isn't planned";
dependabot-no-plan-gate design): `changes` answers plan=false from the pull request's author, so
`plan (pull request)` is skipped and asks the owner for no approval. Every other pull request is
read by its paths, as before.

The conditions are evaluated as GitHub does, with test_tofu_merge_group's evaluator. A false
boolean in the event, such as `draft`, is '' there: GitHub treats both as false."""

import copy
from typing import Any

import pytest
from test_tofu_drafts import step
from test_tofu_merge_group import evaluate, tofu

DEPENDABOT = "dependabot[bot]"
AUTHOR = "github.event.pull_request.user.login"


def pull_request(author: str, *, actor: str | None = None, draft: bool = False) -> dict[str, str]:
    return {
        "github.event_name": "pull_request",
        AUTHOR: author,
        "github.actor": actor or author,
        "github.triggering_actor": actor or author,
        "github.event.pull_request.draft": "true" if draft else "",
    }


def runs(job: dict[str, Any], ident: str, context: dict[str, str]) -> bool:
    return bool(evaluate(step(job, ident)["if"], context))


def problems(workflow: dict[Any, Any]) -> list[str]:
    found = []
    changes = workflow["jobs"]["changes"]
    dependabot = step(changes, "dependabot")
    if not dependabot:
        found.append("changes has no dependabot step")
        return found
    condition = str(dependabot.get("if", ""))
    if AUTHOR not in condition:
        found.append(f"the dependabot step doesn't read the pull request's author: {condition!r}")
    if "github.actor" in condition or "triggering_actor" in condition:
        found.append(f"the dependabot step reads who started the run: {condition!r}")
    if "plan=false" not in str(dependabot.get("run")) or "::notice::" not in str(
        dependabot.get("run")
    ):
        found.append("the dependabot step doesn't answer plan=false with a notice")
    plan = str(changes.get("outputs", {}).get("plan", ""))
    order = [plan.find(f"steps.{each}.outputs.plan") for each in ("draft", "dependabot", "paths")]
    if -1 in order or order != sorted(order):
        found.append(
            f"changes' plan output is {plan!r}, not draft's, dependabot's or the paths' answer"
        )
    return found


def test_tofu_yml_has_the_dependabot_step() -> None:
    assert problems(tofu()) == []


def test_a_dependabot_pull_request_is_answered_without_its_paths() -> None:
    changes = tofu()["jobs"]["changes"]
    context = pull_request(DEPENDABOT)
    assert runs(changes, "dependabot", context)
    assert not runs(changes, "paths", context)
    assert not runs(changes, "draft", context)


def test_a_re_run_by_a_person_is_still_answered_as_dependabot_s() -> None:
    """github.actor is whoever re-ran it; the pull request's author is still Dependabot."""
    changes = tofu()["jobs"]["changes"]
    context = pull_request(DEPENDABOT, actor="a-maintainer")
    assert runs(changes, "dependabot", context)
    assert not runs(changes, "paths", context)


@pytest.mark.parametrize("author", ["a-maintainer", "troupe-run-release[bot]", "dependabot"])
def test_any_other_pull_request_is_read_by_its_paths(author: str) -> None:
    changes = tofu()["jobs"]["changes"]
    context = pull_request(author, actor=DEPENDABOT)
    assert not runs(changes, "dependabot", context)
    assert runs(changes, "paths", context)


def test_a_draft_is_still_answered_by_the_draft_step() -> None:
    changes = tofu()["jobs"]["changes"]
    for author in (DEPENDABOT, "a-maintainer"):
        context = pull_request(author, draft=True)
        assert runs(changes, "draft", context)
        assert not runs(changes, "dependabot", context)
        assert not runs(changes, "paths", context)


def test_dependabot_s_answer_skips_the_pr_plan_and_a_failure_still_plans() -> None:
    """plan=false skips pr-plan before its environment asks for an approval; if `changes` fails, the
    plan runs and asks, as on any pull request."""
    condition = tofu()["jobs"]["pr-plan"]["if"]
    context = pull_request(DEPENDABOT)
    assert not evaluate(
        condition,
        {**context, "needs.changes.result": "success", "needs.changes.outputs.plan": "false"},
    )
    assert evaluate(condition, {**context, "needs.changes.result": "failure"})


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda c: c["steps"].remove(step(c, "dependabot")), "no dependabot step"),
        (
            lambda c: step(c, "dependabot").update(
                {"if": f"${{{{ github.actor == '{DEPENDABOT}' }}}}"}
            ),
            "doesn't read the pull request's author",
        ),
        (
            lambda c: step(c, "dependabot").update(
                {"if": f"${{{{ {AUTHOR} == '{DEPENDABOT}' || github.actor == '{DEPENDABOT}' }}}}"}
            ),
            "reads who started the run",
        ),
        (lambda c: step(c, "dependabot").update(run="echo plan=true"), "plan=false with a notice"),
        (
            lambda c: c["outputs"].update(
                plan=" || ".join(
                    f"steps.{each}.outputs.plan" for each in ("draft", "paths", "dependabot")
                )
            ),
            "plan output",
        ),
    ],
)
def test_a_broken_dependabot_rule_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    workflow = copy.deepcopy(tofu())
    change(workflow["jobs"]["changes"])
    assert any(named in problem for problem in problems(workflow)), problems(workflow)
