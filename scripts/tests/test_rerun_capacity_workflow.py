"""rerun-capacity.yml judges every other workflow's run that didn't pass with
scripts/runner_capacity.py, from the default branch's copy, with only the permissions that needs
(spec: runner-capacity; rerun-never-started-jobs design D3). It skips, before its job starts, an
auto-merge run and a run that failed at startup, neither of which can have a job that never got a
runner (quiet-automation design D1).

GitHub evaluates the workflow, so these tests pin what it's given: when it runs, what it skips,
what its token may do, what it checks out, and that nothing from the event reaches a command except
the run's id and attempt, through env."""

import copy
import re
from typing import Any

import pytest
import yaml
from automation_events import RUNS, STARTS_THE_JUDGE, key, run_context
from conftest import REPO
from test_tofu_merge_group import evaluate

WORKFLOW = REPO / ".github" / "workflows" / "rerun-capacity.yml"
TRIGGERS = {"workflow_run": {"workflows": ["*"], "types": ["completed"]}}
IF = (
    "github.event.workflow_run.name != github.workflow && "
    "github.event.workflow_run.actor.login != 'dependabot[bot]' && "
    "github.event.workflow_run.triggering_actor.login != 'dependabot[bot]' && "
    "github.event.workflow_run.conclusion != 'success' && "
    "github.event.workflow_run.conclusion != 'skipped' && "
    "github.event.workflow_run.path != '.github/workflows/auto-merge.yml' && "
    "github.event.workflow_run.conclusion != 'startup_failure'"
)
PERMISSIONS = {
    "actions": "write",
    "checks": "read",
    "contents": "read",
    "pull-requests": "write",
}
ENV = {
    "GH_TOKEN": "${{ github.token }}",
    "RUN_ID": "${{ github.event.workflow_run.id }}",
    "ATTEMPT": "${{ github.event.workflow_run.run_attempt }}",
}
COMMAND = (
    "uv run --no-config --no-project --python 3.15 scripts/runner_capacity.py rerun "
    '--repository "$GITHUB_REPOSITORY" --run-id "$RUN_ID" --attempt "$ATTEMPT"'
)
PINNED = r"[\w.-]+/[\w.-]+@[0-9a-f]{40}"
HEADER = (
    "# Source: troupe-run/infrastructure. Change it there; copies in other repositories are "
    "delivered."
)


def workflow() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    # YAML 1.1 reads the key `on` as true.
    loaded["on"] = loaded.pop(True, loaded.get("on"))
    return loaded


def problems(found: dict[str, Any]) -> list[str]:
    issues = []
    if found.get("on") != TRIGGERS:
        issues.append(f"it runs on {found.get('on')!r}, not on every workflow's completed runs")
    if found.get("permissions") != {}:
        issues.append(f"the default permissions are {found.get('permissions')!r}, not {{}}")
    jobs = found.get("jobs") or {}
    if set(jobs) != {"judge"}:
        return [*issues, f"its jobs are {sorted(jobs)}, not ['judge']"]
    return issues + job_problems(jobs["judge"])


def job_problems(job: dict[str, Any]) -> list[str]:
    issues = []
    if " ".join(str(job.get("if", "")).split()) != IF:
        issues.append(f"judge runs when {job.get('if')!r}, not {IF!r}")
    if job.get("permissions") != PERMISSIONS:
        issues.append(f"judge's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    steps = job.get("steps") or []
    uses = [str(step["uses"]) for step in steps if "uses" in step]
    actions = [use.split("@")[0] for use in uses]
    if actions != ["actions/checkout", "astral-sh/setup-uv"]:
        issues.append(f"judge uses {uses}, not the checkout and setup-uv alone")
    elif not all(re.fullmatch(PINNED, use) for use in uses):
        # Dependabot excludes this delivered file, so nothing else would catch a tag.
        issues.append(f"judge uses {uses}, not each pinned to a full commit SHA")
    else:
        checkout = next(step for step in steps if "uses" in step).get("with") or {}
        if "ref" in checkout or "repository" in checkout:
            issues.append(f"judge checks out {checkout!r}, not the default branch")
        if checkout.get("persist-credentials") is not False:
            issues.append("judge's checkout keeps its credentials")
    runs = [step for step in steps if "run" in step]
    if len(runs) != 1:
        return [*issues, f"judge runs {len(runs)} commands, not the one script"]
    step = runs[0]
    if " ".join(str(step["run"]).split()) != COMMAND:
        issues.append(f"judge runs {step['run']!r}, not {COMMAND!r}")
    if (step.get("env") or {}) != ENV:
        issues.append(f"judge's script runs with {step.get('env')!r}, not {ENV!r}")
    if re.search(r"\$\{\{", str(step["run"])):
        issues.append("an expression is written into judge's command; pass it through env")
    return issues


def test_the_workflow_is_as_designed() -> None:
    assert problems(workflow()) == []


def test_it_says_where_it_comes_from() -> None:
    assert WORKFLOW.read_text(encoding="utf-8").splitlines()[0] == HEADER


def judge(found: dict[str, Any]) -> dict[str, Any]:
    return found["jobs"]["judge"]  # type: ignore[no-any-return]


def script(found: dict[str, Any]) -> dict[str, Any]:
    return next(step for step in judge(found)["steps"] if "run" in step)


def checkout(found: dict[str, Any]) -> dict[str, Any]:
    return next(step for step in judge(found)["steps"] if "uses" in step)["with"]  # type: ignore[no-any-return]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w["on"]["workflow_run"].update({"workflows": ["CI"]}), "every workflow"),
        (lambda w: w["on"]["workflow_run"].update({"types": ["requested"]}), "every workflow"),
        (lambda w: w["on"].update({"pull_request": None}), "every workflow"),
        (lambda w: w.update({"permissions": {"actions": "write"}}), "not {}"),
        (lambda w: judge(w).pop("if"), "judge runs when"),
        (
            lambda w: judge(w).update({"if": "github.event.workflow_run.conclusion != 'success'"}),
            "judge runs when",
        ),
        (
            lambda w: judge(w).update(
                {
                    "if": judge(w)["if"].replace(
                        " && github.event.workflow_run.conclusion != 'startup_failure'", ""
                    )
                }
            ),
            "judge runs when",
        ),
        (
            lambda w: judge(w).update(
                {
                    "if": judge(w)["if"].replace(
                        "github.event.workflow_run.path != '.github/workflows/auto-merge.yml'",
                        "github.event.workflow_run.name != 'auto-merge'",
                    )
                }
            ),
            "judge runs when",
        ),
        (
            lambda w: judge(w)["permissions"].update({"contents": "write"}),
            "permissions are",
        ),
        (lambda w: judge(w)["permissions"].update({"issues": "write"}), "permissions are"),
        (
            lambda w: checkout(w).update({"ref": "${{ github.event.workflow_run.head_sha }}"}),
            "not the default branch",
        ),
        (lambda w: checkout(w).pop("persist-credentials"), "keeps its credentials"),
        (
            lambda w: next(s for s in judge(w)["steps"] if "uses" in s).update(
                {"uses": "actions/checkout@v7"}
            ),
            "pinned to a full commit SHA",
        ),
        (
            lambda w: judge(w)["steps"].insert(0, {"uses": "actions/cache@v4"}),
            "not the checkout and setup-uv alone",
        ),
        (
            lambda w: next(s for s in judge(w)["steps"] if "setup-uv" in str(s.get("uses"))).update(
                {"uses": "astral-sh/setup-uv@v10"}
            ),
            "pinned to a full commit SHA",
        ),
        (
            lambda w: script(w).update(
                {
                    "run": script(w)["run"].replace(
                        '"$RUN_ID"', "${{ github.event.workflow_run.id }}"
                    )
                }
            ),
            "pass it through env",
        ),
        (
            lambda w: script(w)["env"].update(
                {"BRANCH": "${{ github.event.workflow_run.head_branch }}"}
            ),
            "not {",
        ),
        (lambda w: judge(w)["steps"].append({"run": "echo hi"}), "not the one script"),
    ],
)
def test_each_departure_is_named(change: Any, named: str) -> None:  # noqa: ANN401 (a lambda)
    changed = copy.deepcopy(workflow())
    change(changed)
    assert any(named in problem for problem in problems(changed)), problems(changed)


def test_every_recorded_run_has_an_expectation() -> None:
    assert {key(run) for run in RUNS} == set(STARTS_THE_JUDGE)


@pytest.mark.parametrize("run", RUNS, ids=lambda run: " ".join(key(run)))
def test_the_judge_starts_only_for_a_run_that_can_have_a_never_started_job(
    run: dict[str, Any],
) -> None:
    """An auto-merge run replaced in its queue and a run that failed at startup have no jobs, so
    the judge is skipped for them; every other run that didn't pass or skip is judged, as before."""
    context = {**run_context(run), "github.workflow": "rerun-capacity"}
    assert bool(evaluate(judge(workflow())["if"], context)) is STARTS_THE_JUDGE[key(run)]


def test_the_judge_still_skips_its_own_runs() -> None:
    own = {**run_context(RUNS[0]), "github.workflow": "rerun-capacity"}
    own["github.event.workflow_run.name"] = "rerun-capacity"
    own["github.event.workflow_run.conclusion"] = "failure"
    assert not evaluate(judge(workflow())["if"], own)
