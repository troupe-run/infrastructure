"""dependabot-dispatch.yml starts infrastructure's dependabot-issues when Dependabot acts in troupe
or website, and its auto-merge.yml when a pull request's state changes there; each of its two jobs
can do nothing but its one dispatch (specs: dependency-updates, dependabot-dispatch-credentials;
dependabot-issues-on-events design D1, D2; auto-merge design D8).

GitHub evaluates the workflow, so these tests pin what it's given: when it runs, where its job is
skipped, what its token may do, the environment that holds the key, and the dispatch it sends."""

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
    suite_context,
    verdict_runs,
)
from conftest import REPO
from test_tofu_merge_group import evaluate

WORKFLOW = REPO / ".github" / "workflows" / "dependabot-dispatch.yml"
FIXTURES = REPO / "scripts" / "tests" / "fixtures" / "dependabot-dispatch"
# No pull_request_target: GitHub blocks it on a public repository with no Actions event policy, and
# the targets hold none (#595). A label change arrives as the "hold label" run it completes
# (hold-label-relay design D1, D2).
TRIGGERS = {
    "workflow_run": {
        "workflows": ["Dependabot Updates", "CI", "guard", "claude review", RELAY],
        "types": ["completed"],
    },
    # DCO's check finishing (event-driven-backstops design D4).
    "check_suite": {"types": ["completed"]},
}
# infrastructure holds the file as its source and is started directly (design D1); each job starts
# on its own events only, read in its `if:`, the one place the event is read.
JOBS = {
    "dispatch": {
        "if": "github.repository != 'troupe-run/infrastructure' && github.event_name == "
        "'workflow_run' && github.event.workflow_run.path == "
        "'dynamic/dependabot/dependabot-updates'",
        # main, no inputs: every run reads everything it needs itself.
        "command": "gh workflow run dependabot-issues.yml -R troupe-run/infrastructure --ref main",
    },
    # The events auto-merge.yml's own job starts for, and no others (quiet-automation design D2,
    # D3): its conditions, written once in automation_events.
    "auto-merge": {
        "if": "github.repository != 'troupe-run/infrastructure' && "
        f"((github.event_name == 'check_suite' && {IS_DCO}) || "
        "(github.event_name == 'workflow_run' && github.event.workflow_run.path != "
        f"'dynamic/dependabot/dependabot-updates' && {CAN_CHANGE_A_VERDICT}))",
        "command": "gh workflow run auto-merge.yml -R troupe-run/infrastructure --ref main",
    },
}
DISPATCH = JOBS["dispatch"]["command"]
MINTED = "${{ steps.app-token.outputs.token }}"
HEADER = (
    "# Source: troupe-run/infrastructure. Change it there; copies in other repositories are "
    "delivered."
)


def dispatcher() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    # YAML 1.1 reads the key `on` as true.
    loaded["on"] = loaded.pop(True, loaded.get("on"))
    return loaded


def steps_using(job: dict[str, Any], action: str) -> list[dict[str, Any]]:
    return [step for step in job.get("steps", []) if action in str(step.get("uses", ""))]


def problems(workflow: dict[str, Any]) -> list[str]:
    found = []
    on = workflow.get("on") or {}
    if on != TRIGGERS:
        found.append(
            f"it runs on {on!r}, not on Dependabot's, CI's, guard's, the review's and the hold "
            "label's runs only"
        )
    if workflow.get("permissions") != {}:
        found.append(f"the default permissions are {workflow.get('permissions')!r}, not {{}}")
    jobs = workflow.get("jobs") or {}
    if set(jobs) != set(JOBS):
        return [*found, f"its jobs are {sorted(jobs)}, not {sorted(JOBS)}"]
    for name, wanted in JOBS.items():
        found += job_problems(name, jobs[name], wanted)
    return found


def job_problems(name: str, job: dict[str, Any], wanted: dict[str, str]) -> list[str]:
    found = []
    if " ".join(str(job.get("if", "")).split()) != wanted["if"]:
        found.append(f"{name} runs when {job.get('if')!r}, not {wanted['if']!r}")
    rest = {key: value for key, value in job.items() if key != "if"}
    if re.search(r"github\.event\b", yaml.safe_dump(rest)):
        found.append(f"an expression in {name} reads github.event: nothing from it is passed on")
    environment = job.get("environment")
    env_name = environment.get("name") if isinstance(environment, dict) else environment
    if env_name != "dependabot-dispatch":
        found.append(f"{name}'s environment is {environment!r}, not dependabot-dispatch")
    if job.get("permissions") != {}:
        found.append(f"{name}'s GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    if steps_using(job, "actions/checkout"):
        found.append(f"{name} checks out the repository; it needs no code")
    others = [
        step
        for step in job.get("steps", [])
        if "uses" in step and "create-github-app-token" not in str(step["uses"])
    ]
    if others:
        found.append(f"{name} uses {[step['uses'] for step in others]}; it runs no other action")

    tokens = steps_using(job, "create-github-app-token")
    if len(tokens) != 1:
        found.append(f"{name} doesn't mint exactly one App token")
    else:
        token = tokens[0]
        inputs = token.get("with") or {}
        if token.get("id") != "app-token":
            found.append(f"the token step's id is {token.get('id')!r}, not app-token")
        granted = {key: value for key, value in inputs.items() if key.startswith("permission-")}
        if granted != {"permission-actions": "write"}:
            found.append(f"{name}'s token asks for {granted}, not actions write only")
        if inputs.get("owner") != "troupe-run" or inputs.get("repositories") != "infrastructure":
            found.append(
                f"{name}'s token is for {inputs.get('owner')!r}/{inputs.get('repositories')!r},"
                " not troupe-run/infrastructure only"
            )
        if inputs.get("private-key") != "${{ secrets.DISPATCH_APP_PRIVATE_KEY }}":
            found.append(f"{name}'s token is minted from {inputs.get('private-key')!r}")
        if inputs.get("client-id") != "${{ vars.DISPATCH_APP_CLIENT_ID }}":
            found.append(f"{name}'s token names the App with {inputs.get('client-id')!r}")

    runs = [step for step in job.get("steps", []) if "run" in step]
    if len(runs) != 1:
        found.append(f"{name} runs {len(runs)} commands, not the one dispatch")
    else:
        step = runs[0]
        command = " ".join(str(step["run"]).split())
        if command != wanted["command"]:
            found.append(f"{name} sends {command!r}, not {wanted['command']!r}")
        if (step.get("env") or {}) != {"GH_TOKEN": MINTED}:
            found.append(
                f"{name}'s dispatch runs with {step.get('env')!r}, not the dispatch App's token "
                "only"
            )
    return found


def test_the_workflow_is_as_designed() -> None:
    assert problems(dispatcher()) == []


def test_it_says_where_it_comes_from() -> None:
    """The delivered copies carry the same first line as the guard's other workflows."""
    assert WORKFLOW.read_text(encoding="utf-8").splitlines()[0] == HEADER


def token(jobs: dict[str, Any]) -> dict[str, Any]:
    return steps_using(jobs["dispatch"], "create-github-app-token")[0]["with"]  # type: ignore[no-any-return]


def dispatch(jobs: dict[str, Any]) -> dict[str, Any]:
    return next(step for step in jobs["dispatch"]["steps"] if "run" in step)


def command(jobs: dict[str, Any], run: str) -> None:
    dispatch(jobs)["run"] = run


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w["on"].update({"pull_request": None}), "not on Dependabot's, CI's"),
        (
            lambda w: w["on"].update({"pull_request_target": {"types": ["labeled"]}}),
            "not on Dependabot's, CI's",
        ),
        (lambda w: w["on"].update({"workflow_dispatch": None}), "not on Dependabot's, CI's"),
        (
            lambda w: w["on"]["workflow_run"].update({"workflows": ["CI"]}),
            "not on Dependabot's, CI's",
        ),
        (
            lambda w: w["on"]["workflow_run"].update({"types": ["requested"]}),
            "not on Dependabot's, CI's",
        ),
        (lambda w: w.update({"permissions": {"contents": "read"}}), "not {}"),
        (lambda w: w.pop("permissions"), "not {}"),
        (lambda w: w["jobs"].update({"other": {}}), "not ['auto-merge', 'dispatch']"),
        (lambda w: w["jobs"]["dispatch"].pop("if"), "dispatch runs when"),
        (
            lambda w: w["jobs"]["dispatch"].update({"if": "always()"}),
            "dispatch runs when",
        ),
        (
            lambda w: w["jobs"]["dispatch"].update(
                {
                    "if": "github.repository != 'troupe-run/infrastructure' && github.event_name "
                    "== 'workflow_run' && github.event.workflow_run.name == 'Dependabot Updates'"
                }
            ),
            "dispatch runs when",
        ),
        (lambda w: w["jobs"]["dispatch"].pop("environment"), "not dependabot-dispatch"),
        (
            lambda w: w["jobs"]["dispatch"].update({"environment": "docs"}),
            "not dependabot-dispatch",
        ),
        (
            lambda w: w["jobs"]["dispatch"].update({"permissions": {"actions": "write"}}),
            "dispatch's GITHUB_TOKEN permissions",
        ),
        (
            lambda w: w["jobs"]["dispatch"]["steps"].insert(0, {"uses": "actions/checkout@v7"}),
            "checks out the repository",
        ),
        (
            lambda w: w["jobs"]["dispatch"]["steps"].insert(0, {"uses": "astral-sh/setup-uv@v7"}),
            "it runs no other action",
        ),
        (
            lambda w: token(w["jobs"]).update({"permission-issues": "write"}),
            "not actions write only",
        ),
        (lambda w: token(w["jobs"]).pop("repositories"), "not troupe-run/infrastructure only"),
        (
            lambda w: token(w["jobs"]).update({"repositories": "infrastructure,website"}),
            "not troupe-run/infrastructure only",
        ),
        (
            lambda w: token(w["jobs"]).update(
                {"private-key": "${{ secrets.DOCS_APP_PRIVATE_KEY }}"}
            ),
            "minted from",
        ),
        (
            lambda w: token(w["jobs"]).update({"client-id": "${{ vars.DOCS_APP_CLIENT_ID }}"}),
            "names the App with",
        ),
        (lambda w: command(w["jobs"], DISPATCH.replace("--ref main", "--ref next")), "--ref next"),
        (lambda w: command(w["jobs"], DISPATCH.replace("dependabot-issues", "tofu")), "tofu.yml"),
        (
            lambda w: command(w["jobs"], f"{DISPATCH} -f only=website"),
            "-f only=website",
        ),
        (
            lambda w: dispatch(w["jobs"]).update(
                {
                    "env": {
                        "GH_TOKEN": MINTED,
                        "HEAD": "${{ github.event.workflow_run.head_branch }}",
                    }
                }
            ),
            "reads github.event",
        ),
        (lambda w: w["jobs"]["dispatch"]["steps"].append({"run": "env"}), "not the one dispatch"),
        (
            lambda w: dispatch(w["jobs"]).update({"env": {"GH_TOKEN": "${{ github.token }}"}}),
            "not the dispatch App's token only",
        ),
        # The auto-merge job (auto-merge design D8).
        (lambda w: w["jobs"].pop("auto-merge"), "not ['auto-merge', 'dispatch']"),
        (lambda w: w["jobs"]["auto-merge"].pop("if"), "auto-merge runs when"),
        (
            lambda w: w["jobs"]["auto-merge"].update({"if": "github.repository != 'x'"}),
            "auto-merge runs when",
        ),
        (
            lambda w: next(s for s in w["jobs"]["auto-merge"]["steps"] if "run" in s).update(
                {"run": DISPATCH}
            ),
            "auto-merge sends",
        ),
        (
            lambda w: next(s for s in w["jobs"]["auto-merge"]["steps"] if "run" in s).update(
                {"run": JOBS["auto-merge"]["command"] + " -f pr=${{ github.event.number }}"}
            ),
            "an expression in auto-merge reads github.event",
        ),
        (
            lambda w: steps_using(w["jobs"]["auto-merge"], "create-github-app-token")[0][
                "with"
            ].update({"permission-pull-requests": "write"}),
            "auto-merge's token asks for",
        ),
        (
            lambda w: w["jobs"]["auto-merge"].update({"environment": "auto-merge"}),
            "auto-merge's environment",
        ),
        (
            lambda w: w["on"]["workflow_run"]["workflows"].remove(RELAY),
            "not on Dependabot's, CI's",
        ),
        (lambda w: w["on"].pop("check_suite"), "not on Dependabot's, CI's"),
        (
            lambda w: w["jobs"]["auto-merge"].update(
                {"if": w["jobs"]["auto-merge"]["if"].replace(IS_DCO, "true")}
            ),
            "auto-merge runs when",
        ),
    ],
)
def test_each_way_the_workflow_can_go_wrong_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    workflow = copy.deepcopy(dispatcher())
    change(workflow)
    assert any(named in problem for problem in problems(workflow)), problems(workflow)


# The conditions as GitHub evaluates them, against the fields of real runs
# (fixtures/dependabot-dispatch): a pinned text alone kept a condition on a Dependabot run's title,
# which never matched (#466).
RUNS = json.loads((FIXTURES / "runs.json").read_text(encoding="utf-8"))
DEPENDABOT_RUN = next(run for run in RUNS if run["event"] == "dynamic")
OTHER_RUNS = [run for run in RUNS if run is not DEPENDABOT_RUN]


def started(repository: str, event: str, run: dict[str, Any] | None = None) -> set[str]:
    """The jobs that run for ``event`` in ``repository``, with the triggering run's fields from
    ``run``."""
    context = run_context(run, event) if run else {"github.event_name": event}
    context["github.repository"] = repository
    return {name for name, job in dispatcher()["jobs"].items() if evaluate(job["if"], context)}


def test_the_recorded_dependabot_run_is_titled_for_its_update() -> None:
    """Why the name can't say which workflow ran: Dependabot titles each run for its update."""
    assert DEPENDABOT_RUN["name"] != "Dependabot Updates"
    assert {run["name"] for run in OTHER_RUNS} == {"CI", "guard", "claude review"}


@pytest.mark.parametrize("repository", ["troupe-run/troupe", "troupe-run/website"])
def test_a_dependabot_run_started_by_a_rebase_comment_starts_dependabot_issues_only(
    repository: str,
) -> None:
    assert started(repository, "workflow_run", DEPENDABOT_RUN) == {"dispatch"}


@pytest.mark.parametrize("run", OTHER_RUNS, ids=lambda run: str(run["name"]))
def test_ci_guard_and_the_review_start_auto_merge_only(run: dict[str, Any]) -> None:
    assert started("troupe-run/troupe", "workflow_run", run) == {"auto-merge"}


def relay_run(conclusion: str) -> dict[str, Any]:
    return next(r for r in verdict_runs() if r["name"] == RELAY and r["conclusion"] == conclusion)


def test_a_hold_label_change_s_run_starts_auto_merge_only() -> None:
    """Spec: dependency-updates, "A hold label change reaches the dispatcher through an
    unprivileged run": the relay's run for `hold` succeeds."""
    assert started("troupe-run/website", "workflow_run", relay_run("success")) == {"auto-merge"}


def test_another_label_s_skipped_run_starts_no_job() -> None:
    """Dependabot's `dependencies` and the App's `auto-merged` skip the relay's job, and then
    both of the dispatcher's."""
    assert started("troupe-run/troupe", "workflow_run", relay_run("skipped")) == set()


@pytest.mark.parametrize("run", verdict_runs(), ids=lambda run: " ".join(key(run)))
def test_a_run_starts_auto_merge_exactly_when_auto_merge_would_judge_it(
    run: dict[str, Any],
) -> None:
    """One table for both files (automation_events.STARTS_THE_EVALUATOR), so a dispatch never
    starts a run auto-merge.yml would have skipped here, and never misses one it would judge."""
    wanted = {"auto-merge"} if STARTS_THE_EVALUATOR[key(run)] else set()
    assert started("troupe-run/website", "workflow_run", run) == wanted


@pytest.mark.parametrize("run", RUNS + verdict_runs(), ids=lambda run: " ".join(key(run)))
def test_in_infrastructure_no_job_runs(run: dict[str, Any]) -> None:
    assert started("troupe-run/infrastructure", "workflow_run", run) == set()


def suite_started(repository: str, suite: dict[str, Any]) -> set[str]:
    context = {**suite_context(suite), "github.repository": repository}
    return {name for name, job in dispatcher()["jobs"].items() if evaluate(job["if"], context)}


@pytest.mark.parametrize("repository", ["troupe-run/troupe", "troupe-run/claude-plugins"])
@pytest.mark.parametrize("suite", SUITES, ids=lambda suite: f"{suite['app']} {suite['conclusion']}")
def test_dco_s_check_suite_starts_auto_merge_only(repository: str, suite: dict[str, Any]) -> None:
    """Spec: auto-merge, "DCO's check suite completing starts the evaluator", through the
    dispatcher; another App's suite starts no job, and dependabot-issues never starts for one."""
    wanted = {"auto-merge"} if STARTS_ON_SUITE[suite["app"]] else set()
    assert suite_started(repository, suite) == wanted


@pytest.mark.parametrize("suite", SUITES, ids=lambda suite: f"{suite['app']} {suite['conclusion']}")
def test_in_infrastructure_no_job_runs_for_a_check_suite(suite: dict[str, Any]) -> None:
    """auto-merge.yml takes infrastructure's DCO suites itself."""
    assert suite_started("troupe-run/infrastructure", suite) == set()


def test_a_check_suite_s_job_reaches_the_key_through_no_code() -> None:
    """The key is in the main-only environment, which a check_suite run from the default branch
    enters. No job checks anything out, runs any action but the token's, or reads the event outside
    its `if:` (problems() pins each), so a fork's DCO suite only starts main's auto-merge."""
    assert problems(dispatcher()) == []
    for job in dispatcher()["jobs"].values():
        assert not steps_using(job, "actions/checkout")
