"""hold-label.yml relays a pull request's `hold` label change to the workflows that listen for its
completed run: dependabot-dispatch.yml, and auto-merge.yml in infrastructure (spec:
dependency-updates, "A hold label change reaches the dispatcher through an unprivileged run";
hold-label-relay design D1). It runs on `pull_request`, which GitHub starts in a public repository
with no Actions event policy, where `pull_request_target` fails at startup (#595).

Its conclusion is the signal: `success` for `hold`, `skipped` for any other label. So it holds
nothing a run could misuse, and these tests pin that: no permissions, no environment, no secret or
variable, nothing checked out, and one job, on `hold` alone."""

import copy
import re
from typing import Any

import pytest
import yaml
from automation_events import IS_HOLD, LABELS, RELAY, label_context, spaced
from conftest import REPO
from test_tofu_merge_group import evaluate

WORKFLOW = REPO / ".github" / "workflows" / "hold-label.yml"
TRIGGERS = {"pull_request": {"types": ["labeled", "unlabeled"]}}
HEADER = (
    "# Source: troupe-run/infrastructure. Change it there; copies in other repositories are "
    "delivered."
)


def relay() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    # YAML 1.1 reads the key `on` as true.
    loaded["on"] = loaded.pop(True, loaded.get("on"))
    return loaded


def problems(workflow: dict[str, Any]) -> list[str]:
    found = []
    if workflow.get("name") != RELAY:
        found.append(
            f"it's named {workflow.get('name')!r}, not {RELAY!r}, which its listeners name"
        )
    if workflow.get("on") != TRIGGERS:
        found.append(f"it runs on {workflow.get('on')!r}, not on label changes alone")
    if workflow.get("permissions") != {}:
        found.append(f"the default permissions are {workflow.get('permissions')!r}, not {{}}")
    text = yaml.safe_dump(workflow)
    if re.search(r"\b(secrets|vars)\.", text):
        found.append("it reads a secret or a variable: the relay holds nothing")
    jobs = workflow.get("jobs") or {}
    if list(jobs) != ["hold"]:
        return [*found, f"its jobs are {sorted(jobs)}, not hold only"]
    job = jobs["hold"]
    if spaced(job.get("if")) != IS_HOLD:
        found.append(f"hold runs when {job.get('if')!r}, not {IS_HOLD!r}")
    if "environment" in job:
        found.append(f"hold names the environment {job['environment']!r}: it needs no key")
    if job.get("permissions") not in (None, {}):
        found.append(f"hold's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    steps = job.get("steps") or []
    if steps != [{"run": "true"}]:
        found.append(f"hold's steps are {steps!r}: it does nothing but succeed")
    return found


def test_the_workflow_is_as_designed() -> None:
    assert problems(relay()) == []


def test_it_says_where_it_comes_from() -> None:
    """Delivered with the guard's files, so its copies carry the same first line."""
    assert WORKFLOW.read_text(encoding="utf-8").splitlines()[0] == HEADER


def job(w: dict[str, Any]) -> dict[str, Any]:
    return w["jobs"]["hold"]  # type: ignore[no-any-return]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda w: w.update({"name": "hold"}), "which its listeners name"),
        (lambda w: w.update({"on": {"pull_request_target": TRIGGERS["pull_request"]}}), "runs on"),
        (lambda w: w["on"]["pull_request"].update({"types": ["labeled"]}), "runs on"),
        (lambda w: w["on"].update({"workflow_dispatch": None}), "runs on"),
        (lambda w: w.pop("permissions"), "not {}"),
        (lambda w: w.update({"permissions": {"pull-requests": "read"}}), "not {}"),
        (lambda w: job(w).pop("if"), "hold runs when"),
        (lambda w: job(w).update({"if": "always()"}), "hold runs when"),
        (lambda w: job(w).update({"environment": "dependabot-dispatch"}), "needs no key"),
        (lambda w: job(w).update({"permissions": {"actions": "write"}}), "GITHUB_TOKEN"),
        (lambda w: job(w)["steps"].insert(0, {"uses": "actions/checkout@v7"}), "nothing but"),
        (
            lambda w: job(w)["steps"].append({"run": "echo", "env": {"K": "${{ secrets.K }}"}}),
            "a secret or a variable",
        ),
        (lambda w: w["jobs"].update({"other": {}}), "not hold only"),
    ],
)
def test_each_way_the_workflow_can_go_wrong_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    workflow = copy.deepcopy(relay())
    change(workflow)
    assert any(named in problem for problem in problems(workflow)), problems(workflow)


@pytest.mark.parametrize("label", LABELS, ids=lambda label: f"{label['action']} {label['label']}")
def test_its_job_runs_only_for_a_hold_change(label: dict[str, Any]) -> None:
    """Real label changes (fixtures README): `hold` added and removed, the App's `auto-merged` and
    Dependabot's `dependencies`. Only `hold` takes a runner."""
    assert bool(evaluate(job(relay())["if"], label_context(label))) is (label["label"] == "hold")


# The listeners reach a main-only environment's key, and a fork's pull request can start the relay
# and change its own copy of it. So a listener may read only the fields GitHub sets on the completed
# run, never anything the run wrote, and runs no code but main's (owner's rule: an external pull
# request never leaks a credential). Nothing passes a pull request number or label: auto-merge
# re-reads every open pull request's labels from the API itself (spec: auto-merge, "The evaluator
# never runs a pull request's code").
LISTENERS = {
    "dependabot-dispatch.yml": None,
    "auto-merge.yml": {"ref": "main", "persist-credentials": False},
}
GITHUB_SET = {
    "github.event_name",
    "github.event.workflow_run.path",
    "github.event.workflow_run.conclusion",
    "github.event.workflow_run.event",
    # The App that made a completed check suite: GitHub sets it from the App's own identity, and
    # nothing a pull request writes can change it (event-driven-backstops design D4).
    "github.event.check_suite.app.slug",
}


@pytest.mark.parametrize("name", sorted(LISTENERS))
def test_a_listener_reads_only_what_github_sets_on_the_run(name: str) -> None:
    text = (WORKFLOW.parent / name).read_text(encoding="utf-8")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    read = set(re.findall(r"github\.event(?:_name|(?:\.[A-Za-z_]+)+)", code))
    assert read <= GITHUB_SET, read - GITHUB_SET
    assert "github.head_ref" not in code
    assert "artifact" not in code


@pytest.mark.parametrize(("name", "checkout"), sorted(LISTENERS.items()))
def test_a_listener_runs_no_code_but_main_s(name: str, checkout: dict[str, Any] | None) -> None:
    loaded = yaml.safe_load((WORKFLOW.parent / name).read_text(encoding="utf-8"))
    steps = [step for job in loaded["jobs"].values() for step in job.get("steps", [])]
    checkouts = [s.get("with") for s in steps if "actions/checkout" in str(s.get("uses", ""))]
    assert checkouts == ([] if checkout is None else [checkout])
