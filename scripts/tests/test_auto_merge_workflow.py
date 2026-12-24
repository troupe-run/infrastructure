"""auto-merge.yml runs the evaluator on infrastructure's main, as the troupe-run-merge App, and
carries nothing from what started it (spec: auto-merge, merge-credentials; auto-merge design D1,
D10). Its job's `if:`, the one expression that reads the event, starts it only for a run or label
change that can change a verdict, and only that job waits in the queue of runs (quiet-automation
design D2-D4). GitHub evaluates the workflow, so these tests pin what it's given."""

import copy
import json
import re
from typing import Any

import pytest
import yaml
from automation_events import (
    CAN_CHANGE_A_VERDICT,
    IS_DCO,
    RELAY,
    STARTS_ON_SUITE,
    STARTS_THE_EVALUATOR,
    SUITES,
    key,
    run_context,
    spaced,
    suite_context,
    verdict_runs,
)
from conftest import REPO
from test_app_token_inputs import granted
from test_tofu_merge_group import evaluate

from auto_merge import REPOSITORIES

pytestmark = pytest.mark.oob

WORKFLOW = REPO / ".github" / "workflows" / "auto-merge.yml"
INSTALLATIONS = REPO / "oob" / "app-installations.json"
# A label change arrives as the "hold label" run it completes, not as pull_request_target, which
# GitHub blocks on a public repository unless an Actions event policy allows it (#595;
# hold-label-relay design D2).
TRIGGERS = {
    "workflow_run": {"workflows": ["CI", "guard", "claude review", RELAY], "types": ["completed"]},
    "check_suite": {"types": ["completed"]},
    "schedule": [{"cron": "7,22,37,52 * * * *"}],
    "workflow_dispatch": None,
}
COMMAND = "uv run --locked scripts/auto_merge.py run"
# The schedule and workflow_dispatch always judge; a completed run, the relay's included, only when
# it can change a verdict (quiet-automation design D2, D3).
# DCO's suite completing, which no workflow_run reports (event-driven-backstops design D4).
IF = (
    "(github.event_name != 'workflow_run' && github.event_name != 'check_suite') || "
    f"(github.event_name == 'check_suite' && {IS_DCO}) || "
    f"(github.event_name == 'workflow_run' && {CAN_CHANGE_A_VERDICT})"
)
QUEUE = {"group": "auto-merge", "cancel-in-progress": False}
MINTED = "${{ steps.app-token.outputs.token }}"
# The merge token's reach, written out so widening it is an edit here too, not only in the code
# it guards.
MERGE_APP_SCOPE = "troupe,infrastructure,website,claude-plugins"


def workflow() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    loaded["on"] = loaded.pop(True, loaded.get("on"))
    return loaded


# Every token has metadata, and the action takes no input for it. Every other declared permission
# is asked for, actions_variables included: the action declares no input for it, but builds the
# token from every INPUT_PERMISSION-* variable (lib/get-permissions-from-inputs.js), so it's the
# step's env, where the runner doesn't warn (#556; app-token-inputs design D2). Dropping it (#363,
# #428) made every run's read of AUTO_MERGE a 403 (#429).
UNREQUESTED = {"metadata"}


def declared_permissions() -> dict[str, str]:
    """The merge App's permissions as oob declares them, as create-github-app-token's inputs."""
    apps = json.loads(INSTALLATIONS.read_text(encoding="utf-8"))
    (app,) = [app for app in apps if app["app_slug"] == "troupe-run-merge"]
    return {
        f"permission-{name.replace('_', '-')}": level
        for name, level in app["permissions"].items()
        if name not in UNREQUESTED
    }


def problems(w: dict[str, Any]) -> list[str]:
    found = []
    if w.get("on") != TRIGGERS:
        found.append(f"it runs on {w.get('on')!r}, not {TRIGGERS!r}")
    if w.get("permissions") != {}:
        found.append(f"the default permissions are {w.get('permissions')!r}, not {{}}")
    if "concurrency" in w:
        found.append(
            f"the workflow's concurrency is {w['concurrency']!r}: a run whose job is skipped "
            "would replace a waiting run that judges"
        )
    jobs = w.get("jobs") or {}
    if set(jobs) != {"judge"}:
        return [*found, f"its jobs are {sorted(jobs)}, not judge only"]
    job = jobs["judge"]
    if job.get("concurrency") != QUEUE:
        found.append(f"judge's concurrency is {job.get('concurrency')!r}, not one queue of runs")
    if spaced(job.get("if")) != IF:
        found.append(f"judge runs when {job.get('if')!r}, not {IF!r}")
    rest = {**w, "jobs": {"judge": {k: v for k, v in job.items() if k != "if"}}}
    if re.search(r"github\.event\b", yaml.safe_dump(rest)):
        found.append("an expression reads github.event: a run carries nothing from its trigger")
    environment = job.get("environment") or {}
    if environment != {"name": "auto-merge", "deployment": False}:
        found.append(f"judge's environment is {environment!r}, not auto-merge")
    if job.get("permissions") != {"contents": "read"}:
        found.append(f"judge's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    steps = job.get("steps") or []
    checkouts = [s for s in steps if "actions/checkout" in str(s.get("uses", ""))]
    if len(checkouts) != 1 or checkouts[0].get("with") != {
        "ref": "main",
        "persist-credentials": False,
    }:
        found.append("judge doesn't check out main alone, without credentials")
    tokens = [s for s in steps if "create-github-app-token" in str(s.get("uses", ""))]
    if len(tokens) != 1:
        return [*found, "judge doesn't mint exactly one App token"]
    inputs = tokens[0].get("with") or {}
    asked = granted(tokens[0])
    if asked != declared_permissions():
        found.append(f"the token asks for {asked}, not the App's declared permissions")
    if inputs.get("repositories") != MERGE_APP_SCOPE:
        named = inputs.get("repositories")
        found.append(f"the token is for {named!r}, not the repositories auto-merge judges")
    if inputs.get("private-key") != "${{ secrets.MERGE_APP_PRIVATE_KEY }}":
        found.append(f"the token is minted from {inputs.get('private-key')!r}")
    if inputs.get("client-id") != "${{ vars.MERGE_APP_CLIENT_ID }}":
        found.append(f"the token names the App with {inputs.get('client-id')!r}")
    runs = [s for s in steps if "run" in s]
    if [" ".join(str(s["run"]).split()) for s in runs] != [COMMAND]:
        found.append(f"judge runs {[s['run'] for s in runs]!r}, not {COMMAND!r}")
    elif (runs[0].get("env") or {}) != {"GH_TOKEN": MINTED}:
        found.append(f"the evaluator runs with {runs[0].get('env')!r}, not the App's token only")
    return found


def test_the_workflow_is_as_designed() -> None:
    assert problems(workflow()) == []


def test_the_token_names_exactly_the_repositories_auto_merge_judges() -> None:
    assert ",".join(REPOSITORIES) == MERGE_APP_SCOPE


def test_the_merge_app_is_declared_with_the_probed_permissions() -> None:
    """Queueing needs contents write (design D10's probe); nothing org-wide."""
    assert declared_permissions() == {
        "permission-actions": "read",
        "permission-actions-variables": "read",
        "permission-checks": "read",
        "permission-contents": "write",
        "permission-issues": "write",
        "permission-merge-queues": "write",
        "permission-pull-requests": "write",
    }


def test_the_merge_app_can_close_the_issues_a_pull_request_it_queued_closes() -> None:
    """The merge queue merges as the account that queued the pull request, and GitHub closes the
    issues its closing keywords name only when that account can close them. With "Issues: read",
    every pull request the App queued left its issue open (#550; merge-credentials)."""
    assert declared_permissions()["permission-issues"] == "write"
    assert token(workflow())["permission-issues"] == "write"


def judge(w: dict[str, Any]) -> dict[str, Any]:
    return w["jobs"]["judge"]  # type: ignore[no-any-return]


def token_step(w: dict[str, Any]) -> dict[str, Any]:
    return next(s for s in judge(w)["steps"] if "create-github-app-token" in str(s.get("uses")))


def token(w: dict[str, Any]) -> dict[str, Any]:
    return token_step(w)["with"]  # type: ignore[no-any-return]


def command(w: dict[str, Any]) -> dict[str, Any]:
    return next(s for s in judge(w)["steps"] if "run" in s)


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w["on"].update({"pull_request": None}), "it runs on"),
        (lambda w: w["on"].pop("schedule"), "it runs on"),
        (lambda w: w["on"].pop("check_suite"), "it runs on"),
        (lambda w: w["on"].update({"check_suite": {"types": ["requested"]}}), "it runs on"),
        (lambda w: judge(w).update({"if": IF.replace(IS_DCO, "true")}), "judge runs when"),
        (lambda w: w.update({"permissions": {"contents": "write"}}), "default permissions"),
        (lambda w: w.update({"concurrency": QUEUE}), "a run whose job is skipped"),
        (lambda w: judge(w).pop("concurrency"), "one queue of runs"),
        (lambda w: judge(w).update({"concurrency": {"group": "x"}}), "one queue of runs"),
        (lambda w: judge(w).pop("if"), "judge runs when"),
        (
            lambda w: judge(w).update({"if": IF.replace(CAN_CHANGE_A_VERDICT, "true")}),
            "judge runs when",
        ),
        (
            lambda w: w["on"].update({"pull_request_target": {"types": ["labeled"]}}),
            "it runs on",
        ),
        (lambda w: w["on"]["workflow_run"]["workflows"].remove(RELAY), "it runs on"),
        (lambda w: judge(w).pop("environment"), "not auto-merge"),
        (lambda w: judge(w).update({"environment": "apply"}), "not auto-merge"),
        (lambda w: judge(w).update({"permissions": {"contents": "write"}}), "GITHUB_TOKEN"),
        (
            lambda w: judge(w)["steps"][0]["with"].update({"ref": "${{ github.head_ref }}"}),
            "check out main alone",
        ),
        (
            lambda w: judge(w)["steps"][0]["with"].update(
                {"ref": "${{ github.event.pull_request.head.sha }}"}
            ),
            "reads github.event",
        ),
        (lambda w: token(w).update({"permission-administration": "write"}), "declared permissions"),
        (lambda w: token(w).pop("permission-contents"), "declared permissions"),
        (
            lambda w: token_step(w)["env"].pop("INPUT_PERMISSION-ACTIONS-VARIABLES"),
            "declared permissions",
        ),
        (
            lambda w: token(w).update({"repositories": "troupe"}),
            "the repositories auto-merge judges",
        ),
        (
            lambda w: token(w).update({"private-key": "${{ secrets.TF_VAR_github_app_pem }}"}),
            "minted from",
        ),
        (lambda w: command(w).update({"run": f"{COMMAND} --as-if on"}), "judge runs"),
        (
            lambda w: command(w).update({"env": {"GH_TOKEN": "${{ github.token }}"}}),
            "the App's token only",
        ),
    ],
)
def test_each_way_the_workflow_can_go_wrong_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    w = copy.deepcopy(workflow())
    change(w)
    assert any(named in problem for problem in problems(w)), problems(w)


def starts(context: dict[str, str]) -> bool:
    return bool(evaluate(judge(workflow())["if"], context))


def test_every_recorded_run_of_ci_guard_and_the_review_has_an_expectation() -> None:
    assert {key(run) for run in verdict_runs()} == set(STARTS_THE_EVALUATOR)


@pytest.mark.parametrize("run", verdict_runs(), ids=lambda run: " ".join(key(run)))
def test_a_completed_run_starts_the_evaluator_only_when_it_can_change_a_verdict(
    run: dict[str, Any],
) -> None:
    """Spec: auto-merge, "A completed run starts the evaluator only when it can change a verdict",
    against real runs from #590's window."""
    assert starts(run_context(run)) is STARTS_THE_EVALUATOR[key(run)]


@pytest.mark.parametrize("conclusion", ["success", "skipped"])
def test_only_a_hold_label_change_s_run_starts_the_evaluator(conclusion: str) -> None:
    """Spec: auto-merge, "A hold label change in infrastructure reaches the evaluator through an
    unprivileged run": the relay's run succeeds for `hold`, and is skipped for `auto-merged`."""
    (run,) = [r for r in verdict_runs() if r["name"] == RELAY and r["conclusion"] == conclusion]
    assert starts(run_context(run)) is (conclusion == "success")


@pytest.mark.parametrize("event", ["schedule", "workflow_dispatch"])
def test_the_schedule_and_a_dispatch_always_start_the_evaluator(event: str) -> None:
    """The backstop, and the dispatchers in the other repositories, which choose before they
    dispatch."""
    assert starts({"github.event_name": event})


def test_every_recorded_check_suite_has_an_expectation() -> None:
    assert {suite["app"] for suite in SUITES} == set(STARTS_ON_SUITE)


@pytest.mark.parametrize("suite", SUITES, ids=lambda suite: f"{suite['app']} {suite['conclusion']}")
def test_only_dco_s_check_suite_starts_the_evaluator(suite: dict[str, Any]) -> None:
    """Spec: auto-merge, "DCO's check suite completing starts the evaluator", against real suites:
    the probe's unsigned commit (action_required) and an infrastructure pull request's head."""
    assert starts(suite_context(suite)) is STARTS_ON_SUITE[suite["app"]]


def test_a_fork_s_check_suite_reaches_no_pull_request_code() -> None:
    """A check_suite runs this file from the default branch, like workflow_run. The job checks out
    main alone and reads the event only in its `if:`, so a fork's DCO suite starts main's evaluator
    and nothing of the fork's (event-driven-backstops design D4)."""
    w = workflow()
    assert problems(w) == []
    (checkout,) = [s for s in judge(w)["steps"] if "actions/checkout" in str(s.get("uses", ""))]
    assert checkout["with"] == {"ref": "main", "persist-credentials": False}
    fork = {**suite_context(SUITES[0]), "github.event.check_suite.head_branch": "fork:unsigned"}
    assert starts(fork)
