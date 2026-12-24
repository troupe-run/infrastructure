"""tofu.yml on a merge queue's commit (spec: ci-checks; merge-queue design D5):
`plan (pull request)` reports as skipped, so the queue needs no second approval, nothing else runs,
and the run never shares main's concurrency group, where it would wait behind an apply awaiting
approval. tofu.yml plans no pull request: `plan (pull request)` is a job that never runs, holding no
environment or secret (drop-old-plan-job design D1); tofu-pr-plan.yml plans pull requests.

GitHub evaluates the conditions, so the tests evaluate them the same way, for the context a
merge_group run has: the expressions here use only &&, ||, !, ==, !=, !cancelled(), format(), the
literals true and false, and context references, and the evaluator refuses anything else rather
than guess."""

import copy
import re
from typing import Any

import pytest
import yaml
from conftest import REPO

TOFU = REPO / ".github" / "workflows" / "tofu.yml"
QUEUE_REF = "refs/heads/gh-readonly-queue/main/pr-7-0123456789abcdef0123456789abcdef01234567"
QUEUE_HEAD = "89abcdef0123456789abcdef0123456789abcdef"
REFERENCE = re.compile(r"\b(?:github|needs)(?:\.[A-Za-z_][\w-]*)+")
# Every event tofu.yml takes, each as a run's context has it.
EVENTS = ["merge_group", "workflow_run", "workflow_dispatch", "schedule"]


def tofu() -> dict[Any, Any]:
    loaded = yaml.safe_load(TOFU.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def evaluate(expression: str, context: dict[str, str]) -> object:
    """``expression`` as GitHub evaluates it for a run that isn't cancelled: && and || return an
    operand, as Python's and/or do; a reference to anything ``context`` doesn't hold is ''."""
    text = str(expression).strip()
    if text.startswith("${{") and text.endswith("}}"):
        text = text[3:-2]
    values: list[str] = []

    def lookup(match: re.Match[str]) -> str:
        values.append(context.get(match.group(0), ""))
        return f"_v[{len(values) - 1}]"

    text = REFERENCE.sub(lookup, text)
    # GitHub's boolean literals, outside quoted strings.
    text = re.sub(r"(?<!['\w])(true|false)(?!['\w])", lambda m: m.group(1).title(), text)
    text = text.replace("!cancelled()", "True").replace("&&", " and ").replace("||", " or ")
    # ! binds to the one reference after it, as GitHub's does; any other ! is refused below.
    text = re.sub(r"!(_v\[\d+\])", r"(not \1)", text)
    text = text.replace("format(", "_f(")
    strings: list[str] = re.findall(r"'[^']*'", text)
    bare = re.sub(r"'[^']*'|_v\[\d+\]", " ", text)
    for token in re.split(r"\s+", bare.replace("(", " ").replace(")", " ").replace(",", " ")):
        assert token in ("", "and", "or", "not", "==", "!=", "True", "False", "_f"), (
            token,
            expression,
        )
    assert all("{" not in s or "{0}" in s for s in strings)

    def fmt(template: str, *args: object) -> str:
        return template.format(*args)

    return eval(text, {"__builtins__": {}}, {"_v": values, "_f": fmt})  # noqa: S307


def merge_group_context() -> dict[str, str]:
    return {
        "github.event_name": "merge_group",
        "github.ref": QUEUE_REF,
        "github.event.merge_group.head_sha": QUEUE_HEAD,
    }


def runs_on_merge_group(job: dict[str, Any], jobs: dict[str, Any]) -> bool:
    """Whether a job runs on a merge group: its own condition holds, and the jobs it needs ran (a
    job whose needs were skipped is skipped unless its condition is always())."""
    needs = job.get("needs", [])
    needs = [needs] if isinstance(needs, str) else list(needs)
    condition = job.get("if", "success()")
    if "always()" in str(condition):
        return True
    if any(not runs_on_merge_group(jobs[name], jobs) for name in needs):
        return False
    if condition == "success()":
        return True
    context = merge_group_context()
    for name in needs:
        context[f"needs.{name}.result"] = "success"
    return bool(evaluate(condition, context))


def test_tofu_runs_on_every_commit_a_merge_queue_tests() -> None:
    assert "merge_group" in tofu()[True]  # YAML 1.1 reads the key `on` as true


def test_on_a_merge_group_no_job_runs_and_pr_plan_reports_as_skipped() -> None:
    jobs = tofu()["jobs"]
    assert jobs["pr-plan"]["name"] == "plan (pull request)"
    running = [name for name, job in jobs.items() if runs_on_merge_group(job, jobs)]
    assert running == []


def pr_plan_problems(workflow: dict[Any, Any]) -> list[str]:
    """What would let tofu.yml's `plan (pull request)` plan, or reach a credential."""
    found = []
    on = workflow[True]  # YAML 1.1 reads the key `on` as true
    if sorted(on) != sorted(EVENTS):
        found.append(f"tofu.yml runs on {sorted(on)!r}, not {sorted(EVENTS)!r}")
    job = workflow["jobs"]["pr-plan"]
    for event in EVENTS:
        if evaluate(job.get("if", "true"), {"github.event_name": event}) is not False:
            found.append(f"pr-plan's condition isn't false on {event}")
    for key in ("environment", "env", "needs", "permissions", "outputs"):
        if key in job:
            found.append(f"pr-plan has {key}")
    if "secrets." in str(job) or "${{" in str(job.get("steps")):
        found.append("pr-plan's steps read an expression")
    return found


def test_pr_plan_never_runs_and_holds_nothing() -> None:
    assert pr_plan_problems(tofu()) == []


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w[True].update(pull_request=None), "tofu.yml runs on"),
        (
            lambda w: w["jobs"]["pr-plan"].update({"if": "${{ true }}"}),
            "isn't false on merge_group",
        ),
        (lambda w: w["jobs"]["pr-plan"].pop("if"), "isn't false on schedule"),
        (
            lambda w: w["jobs"]["pr-plan"].update({"if": "github.event_name == 'workflow_run'"}),
            "isn't false on workflow_run",
        ),
        (
            lambda w: w["jobs"]["pr-plan"].update({"environment": "plan-pr"}),
            "pr-plan has environment",
        ),
        (
            lambda w: w["jobs"]["pr-plan"]["steps"].append(
                {"run": "x", "env": {"K": "${{ secrets.TF_VAR_state_passphrase }}"}}
            ),
            "steps read an expression",
        ),
    ],
)
def test_a_pr_plan_that_could_plan_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    workflow = copy.deepcopy(tofu())
    change(workflow)
    assert any(named in problem for problem in pr_plan_problems(workflow)), pr_plan_problems(
        workflow
    )


def test_the_evaluation_can_say_yes() -> None:
    """The evaluator isn't false for everything: a green CI run on main runs the plan of main."""
    context = {
        "github.ref": "refs/heads/main",
        "github.event_name": "workflow_run",
        "github.event.workflow_run.conclusion": "success",
    }
    assert evaluate(tofu()["jobs"]["plan"]["if"], context) is True


def test_a_merge_group_s_concurrency_group_is_its_own() -> None:
    group = evaluate(tofu()["concurrency"]["group"].removeprefix("tofu-"), merge_group_context())
    assert group == f"mq-{QUEUE_HEAD}"


@pytest.mark.parametrize(
    ("context", "expected"),
    [
        ({"github.event_name": "workflow_run"}, "main"),
        ({"github.event_name": "schedule"}, "main"),
        ({"github.event_name": "workflow_dispatch"}, "main"),
    ],
)
def test_every_other_run_keeps_its_concurrency_group(
    context: dict[str, str], expected: str
) -> None:
    assert evaluate(tofu()["concurrency"]["group"].removeprefix("tofu-"), context) == expected


def test_a_merge_group_s_run_is_never_cancelled_by_another() -> None:
    cancel = tofu()["concurrency"]["cancel-in-progress"]
    assert evaluate(cancel, merge_group_context()) is False
