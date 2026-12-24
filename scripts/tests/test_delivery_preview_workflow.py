"""ci.yml's delivery preview jobs: skipped on a draft, run on everything else, a matrix of the
changed targets, and one required `delivery preview` check that reports on every run (spec:
ci-checks, "The delivery preview is a required check that reports on every run"; delivery-preview
design D4). Each condition is pinned, and each test below breaks one and checks it's named."""

import copy
import json
from collections.abc import Callable
from typing import Any, cast

import pytest
from test_ci_workflow import ci, condition, needs, step

import delivery_preview

# A push or merge group has no pull request, and a missing value is falsy, so `!` of it is true.
NOT_DRAFT = "!github.event.pull_request.draft"
PREVIEW_IF = (
    "!cancelled() && needs.deliveries.result == 'success' "
    "&& needs.deliveries.outputs.targets != '[]'"
)
RESULT_IF = f"always() && {NOT_DRAFT}"
CAPACITY_IF = (
    "needs.delivery-preview.result != 'success' && needs.delivery-preview.result != 'skipped'"
)
RESULT_ENV = {
    "PREVIEWS": "${{ needs.delivery-preview.result }}",
    "DELIVERIES": "${{ needs.deliveries.result }}",
    "TARGETS": "${{ needs.deliveries.outputs.targets }}",
}


def run_text(job: dict[str, Any]) -> str:
    return " ".join(" ".join(str(s.get("run", "")) for s in job["steps"]).split())


def deliveries_problems(jobs: dict[str, Any]) -> list[str]:
    found = []
    deliveries = jobs["deliveries"]
    if condition(deliveries) != NOT_DRAFT:
        found.append(f"deliveries runs on {condition(deliveries)!r}, not every run but a draft's")
    if needs(deliveries):
        found.append("deliveries waits on another job; it answers from contents alone")
    if 'delivery_preview.py changed >> "$GITHUB_OUTPUT"' not in run_text(deliveries):
        found.append("deliveries doesn't write delivery_preview.py changed's answer")
    if deliveries.get("outputs", {}).get("targets") != "${{ steps.changed.outputs.targets }}":
        found.append("deliveries' output targets isn't the changed step's answer")
    return found


def preview_problems(jobs: dict[str, Any]) -> list[str]:
    found = []
    preview = jobs["delivery-preview"]
    if needs(preview) != ["deliveries"] or condition(preview) != PREVIEW_IF:
        found.append(f"the previews run on {condition(preview)!r}, not {PREVIEW_IF!r}")
    matrix = preview.get("strategy", {}).get("matrix", {})
    if matrix.get("target") != "${{ fromJSON(needs.deliveries.outputs.targets) }}":
        found.append("the previews' matrix isn't deliveries' targets")
    if preview.get("strategy", {}).get("fail-fast") is not False:
        found.append("one target's failure cancels the others: set fail-fast: false")
    if preview.get("name") != "delivery preview (${{ matrix.target }})":
        found.append("a preview job doesn't name its target")
    command = run_text(preview)
    if 'delivery_preview.py run --target "$TARGET"' not in command:
        found.append("a preview doesn't run delivery_preview.py run for its target")
    return found


def result_problems(jobs: dict[str, Any]) -> list[str]:
    found = []
    result = jobs["delivery-preview-result"]
    if result.get("name") != "delivery preview":
        found.append(
            f"the previews' result is named {result.get('name')!r}, not 'delivery preview'"
        )
    if sorted(needs(result)) != ["deliveries", "delivery-preview"]:
        found.append("the previews' result must need deliveries and the previews")
    if condition(result) != RESULT_IF:
        found.append(f"the previews' result runs on {condition(result)!r}, not {RESULT_IF!r}")
    judged = step_named(result, "The previews' result")
    if judged.get("env") != RESULT_ENV or "delivery_preview.py result" not in str(
        judged.get("run")
    ):
        found.append("the previews' result isn't judged by delivery_preview.py result")
    capacity = step(result, "capacity")
    if condition(capacity) != CAPACITY_IF or "runner_capacity.py legs" not in str(
        capacity.get("run")
    ):
        found.append("`delivery preview` doesn't name never-started previews first")
    granted = result.get("permissions") or {}
    if granted.get("actions") != "read" or granted.get("checks") != "read":
        found.append(f"`delivery preview` can't read the run's jobs and annotations: {granted!r}")
    return found


def step_named(job: dict[str, Any], name: str) -> dict[str, Any]:
    return next((each for each in job["steps"] if each.get("name") == name), {})


def expressions_in_commands(jobs: dict[str, Any]) -> list[str]:
    return [
        f"{name} writes an expression into a command; pass it through env"
        for name in ("deliveries", "delivery-preview", "delivery-preview-result")
        for each in jobs[name]["steps"]
        if "${{" in str(each.get("run", ""))
    ]


def problems(workflow: dict[str, Any]) -> list[str]:
    jobs = workflow["jobs"]
    on = cast(dict[Any, Any], workflow)[True]  # YAML 1.1 reads the key `on` as true
    found = (
        []
        if "merge_group" in on and "push" in on
        else ["ci.yml doesn't run on merge groups and pushes"]
    )
    return (
        found
        + deliveries_problems(jobs)
        + preview_problems(jobs)
        + result_problems(jobs)
        + expressions_in_commands(jobs)
    )


def test_the_preview_runs_on_every_run_but_a_drafts_and_always_reports() -> None:
    assert problems(ci()) == []


Change = Callable[[dict[str, Any]], object]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (
            lambda jobs: jobs["deliveries"].update({"if": "github.event_name == 'pull_request'"}),
            "deliveries runs on",
        ),
        (lambda jobs: jobs["deliveries"].update({"needs": "changes"}), "answers from contents"),
        (
            lambda jobs: jobs["deliveries"]["steps"][-1].update({"run": "true"}),
            "delivery_preview.py changed",
        ),
        (
            lambda jobs: jobs["delivery-preview"].update({"if": "!cancelled()"}),
            "the previews run on",
        ),
        (
            lambda jobs: jobs["delivery-preview"]["strategy"].update({"fail-fast": True}),
            "fail-fast",
        ),
        (
            lambda jobs: jobs["delivery-preview"]["strategy"]["matrix"].update(
                {"target": ["troupe"]}
            ),
            "matrix",
        ),
        (
            lambda jobs: jobs["delivery-preview"].update({"name": "delivery preview"}),
            "name its target",
        ),
        (lambda jobs: jobs["delivery-preview-result"].update({"name": "previews"}), "is named"),
        (lambda jobs: jobs["delivery-preview-result"].update({"if": "always()"}), "result runs on"),
        (
            lambda jobs: jobs["delivery-preview-result"].update({"needs": ["delivery-preview"]}),
            "must need",
        ),
        (lambda jobs: jobs["delivery-preview-result"].update({"permissions": {}}), "can't read"),
        (
            lambda jobs: jobs["delivery-preview-result"]["steps"].remove(
                step(jobs["delivery-preview-result"], "capacity")
            ),
            "never-started",
        ),
        (
            lambda jobs: step_named(jobs["delivery-preview-result"], "The previews' result").update(
                {"run": "delivery_preview.py result ${{ needs.deliveries.result }}"}
            ),
            "pass it through env",
        ),
        (
            lambda jobs: jobs["delivery-preview"]["steps"][-1].update(
                {"run": "delivery_preview.py run --target ${{ matrix.target }}"}
            ),
            "pass it through env",
        ),
    ],
)
def test_a_changed_condition_is_named(change: Change, named: str) -> None:
    workflow = copy.deepcopy(ci())
    change(workflow["jobs"])
    assert any(named in problem for problem in problems(workflow)), problems(workflow)


def test_without_merge_group_its_named() -> None:
    workflow = copy.deepcopy(ci())
    del cast(dict[Any, Any], workflow)[True]["merge_group"]
    assert "ci.yml doesn't run on merge groups and pushes" in problems(workflow)


# How the required check judges what ran


@pytest.mark.parametrize(
    ("previews", "deliveries", "targets"),
    [
        ("success", "success", '["troupe"]'),
        ("success", "success", '["troupe", "website"]'),
        ("skipped", "success", "[]"),
    ],
)
def test_the_check_passes(previews: str, deliveries: str, targets: str) -> None:
    assert delivery_preview.result_problem(previews, deliveries, targets) is None


@pytest.mark.parametrize(
    ("previews", "deliveries", "targets", "named"),
    [
        ("skipped", "failure", "", "`deliveries` was failure"),
        ("skipped", "cancelled", "", "`deliveries` was cancelled"),
        ("skipped", "", "", "`deliveries` was not run"),
        ("skipped", "success", '["troupe"]', 'answered targets=["troupe"]'),
        ("skipped", "success", "", "answered targets=(nothing)"),
        ("success", "success", "[]", "the previews passed, but `deliveries` answered targets=[]"),
        ("success", "success", "", "passed, but `deliveries` answered targets=(nothing), so none"),
        ("failure", "success", '["troupe"]', "each one's own check names what went wrong"),
        ("cancelled", "success", '["troupe"]', "no runner (GitHub capacity)"),
        ("abandoned", "success", '["troupe"]', "is abandoned, GitHub's result when one of them"),
        ("timed_out", "success", '["troupe"]', "`timed_out` isn't one GitHub is known to report"),
        ("", "success", '["troupe"]', "the previews' result is empty"),
    ],
)
def test_the_check_fails_naming_why(
    previews: str, deliveries: str, targets: str, named: str
) -> None:
    problem = delivery_preview.result_problem(previews, deliveries, targets)
    assert problem is not None
    assert named in problem


def test_the_result_command_exits_on_the_judgement(capfd: pytest.CaptureFixture[str]) -> None:
    assert delivery_preview.main(["result", "skipped", "success", "[]"], {}) == 0
    assert "delivery preview: passed (targets checked: [])" in capfd.readouterr().out
    env = {"GITHUB_ACTIONS": "true"}
    assert delivery_preview.main(["result", "failure", "success", json.dumps(["troupe"])], env) == 1
    assert capfd.readouterr().out.startswith("::error::delivery preview: the previews' result")


def test_abandoned_previews_are_named_as_no_runner_and_not_refused_as_unknown(
    capfd: pytest.CaptureFixture[str],
) -> None:
    """GitHub gives `abandoned` when a matrix job never got a runner (#581)."""
    assert delivery_preview.main(["result", "abandoned", "success", '["troupe"]'], {}) == 1
    out = capfd.readouterr().out
    assert out.startswith("delivery preview: the previews' result is abandoned, GitHub's result")
    assert 'named above as "no runner (GitHub capacity)"' in out
    assert "isn't one GitHub is known to report" not in out
