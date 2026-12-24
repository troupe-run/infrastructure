"""rerun-capacity.yml judges every other workflow's run that didn't pass with
scripts/runner_capacity.py, from the default branch's copy, with only the permissions that needs
(spec: runner-capacity; rerun-never-started-jobs design D3). After each judge, in the judge's job,
and hourly, its sweep re-runs what lost a job to capacity with scripts/runner_capacity_sweep.py
(pace-capacity-retries design D2, D7; event-driven-backstops design D2). The
judge skips, before its job starts, an auto-merge run and a run that failed at startup, neither of
which can have a job that never got a runner (quiet-automation design D1).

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
TRIGGERS = {
    "workflow_run": {"workflows": ["*"], "types": ["completed"]},
    "schedule": [{"cron": "41 * * * *"}],
}
IF = (
    "github.event_name == 'workflow_run' && "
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
SWEEP_IF = "github.event_name == 'schedule'"
JUDGE_SWEEP_IF = "${{ !cancelled() }}"
SWEEP_PERMISSIONS = {
    "actions": "write",
    "checks": "read",
    "contents": "read",
    "pull-requests": "read",
}
SWEEP_ENV = {"GH_TOKEN": "${{ github.token }}"}
SWEEP_COMMAND = (
    "uv run --no-config --no-project --python 3.15 scripts/runner_capacity_sweep.py sweep "
    '--repository "$GITHUB_REPOSITORY"'
)
SWEEP_CHECKOUT = {
    "persist-credentials": False,
    "sparse-checkout": "scripts/runner_capacity.py\nscripts/runner_capacity_sweep.py\n",
    "sparse-checkout-cone-mode": False,
}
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
    if set(jobs) != {"judge", "sweep"}:
        return [*issues, f"its jobs are {sorted(jobs)}, not ['judge', 'sweep']"]
    return issues + job_problems(jobs["judge"]) + sweep_problems(jobs["sweep"])


def sweep_problems(job: dict[str, Any]) -> list[str]:
    """The sweep runs only on the schedule, with a token that can re-run and read but comment on
    nothing, checks out only its two scripts, and takes nothing from an event (design D7)."""
    issues = []
    if " ".join(str(job.get("if", "")).split()) != SWEEP_IF:
        issues.append(f"sweep runs when {job.get('if')!r}, not {SWEEP_IF!r}")
    if job.get("permissions") != SWEEP_PERMISSIONS:
        issues.append(f"sweep's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    if job.get("timeout-minutes") != 10:
        issues.append(f"sweep's timeout is {job.get('timeout-minutes')!r} minutes, not 10")
    steps = job.get("steps") or []
    uses = [str(step["uses"]) for step in steps if "uses" in step]
    if [use.split("@")[0] for use in uses] != ["actions/checkout", "astral-sh/setup-uv"]:
        issues.append(f"sweep uses {uses}, not the checkout and setup-uv alone")
    elif not all(re.fullmatch(PINNED, use) for use in uses):
        issues.append(f"sweep uses {uses}, not each pinned to a full commit SHA")
    elif (next(step for step in steps if "uses" in step).get("with") or {}) != SWEEP_CHECKOUT:
        issues.append("sweep's checkout isn't its two scripts alone, from the default branch")
    runs = [step for step in steps if "run" in step]
    if len(runs) != 1:
        return [*issues, f"sweep runs {len(runs)} commands, not the one script"]
    step = runs[0]
    if " ".join(str(step["run"]).split()) != SWEEP_COMMAND:
        issues.append(f"sweep runs {step['run']!r}, not {SWEEP_COMMAND!r}")
    if (step.get("env") or {}) != SWEEP_ENV:
        issues.append(f"sweep's script runs with {step.get('env')!r}, not {SWEEP_ENV!r}")
    if re.search(r"\$\{\{", str(step["run"])):
        issues.append("an expression is written into sweep's command")
    return issues


def job_problems(job: dict[str, Any]) -> list[str]:
    issues = []
    if " ".join(str(job.get("if", "")).split()) != IF:
        issues.append(f"judge runs when {job.get('if')!r}, not {IF!r}")
    if job.get("permissions") != PERMISSIONS:
        issues.append(f"judge's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    if job.get("timeout-minutes") != 10:
        issues.append(f"judge's timeout is {job.get('timeout-minutes')!r} minutes, not 10")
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
        if checkout != SWEEP_CHECKOUT:
            issues.append("judge's checkout isn't the two scripts alone")
    runs = [step for step in steps if "run" in step]
    if len(runs) != 2:
        return [*issues, f"judge runs {len(runs)} commands, not the judge and the sweep"]
    issues += judge_step_problems(runs[0])
    return issues + judge_sweep_problems(runs[1])


def judge_sweep_problems(step: dict[str, Any]) -> list[str]:
    """The sweep's step in the judge's job runs after the judge whatever it decided, as the
    scheduled sweep does, and reads nothing from the event (event-driven-backstops design D2)."""
    issues = []
    if " ".join(str(step.get("if", "")).split()) != JUDGE_SWEEP_IF:
        issues.append(f"the judge's sweep runs when {step.get('if')!r}, not {JUDGE_SWEEP_IF!r}")
    if " ".join(str(step["run"]).split()) != SWEEP_COMMAND:
        issues.append(f"the judge's sweep runs {step['run']!r}, not {SWEEP_COMMAND!r}")
    if (step.get("env") or {}) != SWEEP_ENV:
        issues.append(f"the judge's sweep runs with {step.get('env')!r}, not {SWEEP_ENV!r}")
    if re.search(r"\$\{\{", str(step["run"])):
        issues.append("an expression is written into the judge's sweep command")
    return issues


def judge_step_problems(step: dict[str, Any]) -> list[str]:
    issues = []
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


def judge_sweep(found: dict[str, Any]) -> dict[str, Any]:
    return [step for step in judge(found)["steps"] if "run" in step][1]  # type: ignore[no-any-return]


def sweep(found: dict[str, Any]) -> dict[str, Any]:
    return found["jobs"]["sweep"]  # type: ignore[no-any-return]


def sweep_script(found: dict[str, Any]) -> dict[str, Any]:
    return next(step for step in sweep(found)["steps"] if "run" in step)


def checkout(found: dict[str, Any]) -> dict[str, Any]:
    return next(step for step in judge(found)["steps"] if "uses" in step)["with"]  # type: ignore[no-any-return]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w["on"]["workflow_run"].update({"workflows": ["CI"]}), "every workflow"),
        (lambda w: w["on"]["workflow_run"].update({"types": ["requested"]}), "every workflow"),
        (lambda w: w["on"].update({"pull_request": None}), "every workflow"),
        (lambda w: w["on"].pop("schedule"), "every workflow"),
        (lambda w: w["on"].update({"schedule": [{"cron": "*/5 * * * *"}]}), "every workflow"),
        (
            lambda w: judge(w).update(
                {"if": judge(w)["if"].replace("github.event_name == 'workflow_run' && ", "")}
            ),
            "judge runs when",
        ),
        (lambda w: sweep(w).update({"if": "always()"}), "sweep runs when"),
        (lambda w: sweep(w)["permissions"].update({"pull-requests": "write"}), "sweep's GITHUB"),
        (lambda w: sweep(w)["permissions"].update({"contents": "write"}), "sweep's GITHUB"),
        (lambda w: sweep(w).update({"timeout-minutes": 60}), "sweep's timeout"),
        (
            lambda w: next(s for s in sweep(w)["steps"] if "uses" in s)["with"].update(
                {"ref": "${{ github.event.workflow_run.head_sha }}"}
            ),
            "two scripts alone",
        ),
        (
            lambda w: next(s for s in sweep(w)["steps"] if "uses" in s)["with"].pop(
                "persist-credentials"
            ),
            "two scripts alone",
        ),
        (
            lambda w: next(s for s in sweep(w)["steps"] if "uses" in s).update(
                {"uses": "actions/checkout@v7"}
            ),
            "sweep uses",
        ),
        (
            lambda w: sweep_script(w).update(
                {"run": sweep_script(w)["run"] + " --since ${{ github.event.schedule }}"}
            ),
            "sweep runs 'uv",
        ),
        (
            lambda w: sweep_script(w)["env"].update({"REF": "${{ github.head_ref }}"}),
            "sweep's script runs with",
        ),
        (lambda w: sweep(w)["steps"].append({"run": "echo hi"}), "sweep runs 2 commands"),
        (lambda w: w["jobs"].pop("sweep"), "not ['judge', 'sweep']"),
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
        (lambda w: judge(w)["steps"].append({"run": "echo hi"}), "not the judge and the sweep"),
        (lambda w: judge(w)["steps"].pop(), "not the judge and the sweep"),
        (lambda w: judge_sweep(w).update({"if": "success()"}), "the judge's sweep runs when"),
        (lambda w: judge_sweep(w).pop("if"), "the judge's sweep runs when"),
        (
            lambda w: judge_sweep(w).update(
                {"run": judge_sweep(w)["run"] + " --run ${{ github.event.workflow_run.id }}"}
            ),
            "the judge's sweep runs 'uv",
        ),
        (
            lambda w: judge_sweep(w)["env"].update(
                {"RUN_ID": "${{ github.event.workflow_run.id }}"}
            ),
            "the judge's sweep runs with",
        ),
        (lambda w: judge(w).update({"timeout-minutes": 5}), "judge's timeout"),
        (
            lambda w: checkout(w).update({"sparse-checkout": "scripts/runner_capacity.py"}),
            "two scripts alone",
        ),
        (
            lambda w: judge(w)["steps"].insert(2, judge(w)["steps"].pop()),
            "judge runs 'uv",
        ),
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
    context = {
        **run_context(run),
        "github.workflow": "rerun-capacity",
        "github.event_name": "workflow_run",
    }
    assert bool(evaluate(judge(workflow())["if"], context)) is STARTS_THE_JUDGE[key(run)]


def test_the_judge_still_skips_its_own_runs() -> None:
    own = {
        **run_context(RUNS[0]),
        "github.workflow": "rerun-capacity",
        "github.event_name": "workflow_run",
    }
    own["github.event.workflow_run.name"] = "rerun-capacity"
    own["github.event.workflow_run.conclusion"] = "failure"
    assert not evaluate(judge(workflow())["if"], own)


def test_on_the_schedule_only_the_sweep_runs() -> None:
    """A schedule's event has no workflow_run, so every one of the judge's other tests reads ''."""
    context = {"github.event_name": "schedule", "github.workflow": "rerun-capacity"}
    assert not evaluate(judge(workflow())["if"], context)
    assert evaluate(sweep(workflow())["if"], context)


def test_on_a_completed_run_only_the_judge_runs() -> None:
    context = {
        **run_context(RUNS[0]),
        "github.workflow": "rerun-capacity",
        "github.event_name": "workflow_run",
    }
    assert not evaluate(sweep(workflow())["if"], context)
