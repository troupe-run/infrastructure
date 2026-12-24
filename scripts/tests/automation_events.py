"""The completed runs and label changes that start troupe-run's background automation, and which of
them each workflow's job acts on (quiet-automation design D1-D3; hold-label-relay design D1, D2;
specs: auto-merge, runner-capacity, dependency-updates).

The conditions are written once here, and auto-merge.yml, dependabot-dispatch.yml and
hold-label.yml are each pinned to contain theirs, so they can't drift apart. A label change reaches
the first two only as the "hold label" run it completes. The events are real (fixtures README); the
expectations are one table per question, keyed by (workflow, event, conclusion) or by label."""

import json
from typing import Any

from conftest import REPO

FIXTURES = REPO / "scripts" / "tests" / "fixtures" / "automation-events"
RUNS: list[dict[str, Any]] = json.loads((FIXTURES / "runs.json").read_text(encoding="utf-8"))
LABELS: list[dict[str, Any]] = json.loads((FIXTURES / "labels.json").read_text(encoding="utf-8"))
SUITES: list[dict[str, Any]] = json.loads((FIXTURES / "suites.json").read_text(encoding="utf-8"))

# D2: a completed CI, guard or review run that can change a verdict. Outside a merge group, a
# cancelled run was replaced by a newer push's, and a skipped one changed nothing; in a merge group,
# success and skipped leave nothing to do, while a failure or cancellation is a drop to re-queue.
CAN_CHANGE_A_VERDICT = (
    "github.event.workflow_run.conclusion != 'skipped' && "
    "(github.event.workflow_run.conclusion != 'cancelled' || "
    "github.event.workflow_run.event == 'merge_group') && "
    "(github.event.workflow_run.conclusion != 'success' || "
    "github.event.workflow_run.event != 'merge_group')"
)
# D3: `hold` is the one pull-request label the evaluator reads. hold-label.yml's job runs on it
# alone, so its run succeeds for a `hold` change and is skipped for any other (hold-label-relay
# design D1).
IS_HOLD = "github.event.label.name == 'hold'"
# DCO's check suite completing, which no workflow_run reports: DCO is its own App, so its check
# finishing after CI started no listener (event-driven-backstops design D4; the probe's run
# 51577900935 logged this slug). Any other App's suite starts nothing.
IS_DCO = "github.event.check_suite.app.slug == 'dco'"
# Whether a completed check suite starts the evaluator, by the App that made it. Every suite in
# SUITES is here.
STARTS_ON_SUITE = {"dco": True, "github-actions": False}

# The relay a label change reaches the listeners through: GitHub blocks pull_request_target on a
# public repository with no Actions event policy (#595).
RELAY = "hold label"
# The runs whose completion the listeners judge with CAN_CHANGE_A_VERDICT: the relay's run is a
# pull_request run, so the same condition starts them for a `hold` change and skips another label's
# (design D2).
VERDICT_WORKFLOWS = ("CI", "guard", "claude review", RELAY)

# Whether a completed run starts the evaluator (spec: auto-merge, "A completed run starts the
# evaluator only when it can change a verdict"). Every CI, guard and review run in RUNS is here.
STARTS_THE_EVALUATOR = {
    ("CI", "pull_request", "success"): True,
    ("CI", "pull_request", "failure"): True,
    ("CI", "pull_request", "cancelled"): False,
    ("CI", "pull_request", "skipped"): False,
    ("CI", "push", "success"): True,
    ("guard", "push", "success"): True,
    ("guard", "pull_request", "failure"): True,
    ("guard", "pull_request", "cancelled"): False,
    ("claude review", "pull_request", "success"): True,
    ("claude review", "pull_request_review_comment", "success"): True,
    ("claude review", "pull_request_review_comment", "skipped"): False,
    ("CI", "merge_group", "failure"): True,
    ("CI", "merge_group", "cancelled"): True,
    ("CI", "merge_group", "success"): False,
    ("guard", "merge_group", "success"): False,
    ("claude review", "merge_group", "skipped"): False,
    (RELAY, "pull_request", "success"): True,
    (RELAY, "pull_request", "skipped"): False,
}

# Whether rerun-capacity's judge starts for a completed run (spec: runner-capacity). Every run in
# RUNS is here: none was started by Dependabot.
STARTS_THE_JUDGE = {
    **{key: key[2] not in ("success", "skipped") for key in STARTS_THE_EVALUATOR},
    ("auto-merge", "workflow_dispatch", "cancelled"): False,
    ("auto-merge", "workflow_run", "cancelled"): False,
    ("dependabot-dispatch", "pull_request_target", "startup_failure"): False,
}


def key(run: dict[str, Any]) -> tuple[str, str, str]:
    return (str(run["name"]), str(run["event"]), str(run["conclusion"]))


def verdict_runs() -> list[dict[str, Any]]:
    return [run for run in RUNS if run["name"] in VERDICT_WORKFLOWS]


def run_context(run: dict[str, Any], event_name: str = "workflow_run") -> dict[str, str]:
    """What ``github.*`` holds when ``run`` completes and starts a workflow_run."""
    context = {"github.event_name": event_name}
    for field, value in run.items():
        if field in ("actor", "triggering_actor"):
            context[f"github.event.workflow_run.{field}.login"] = str(value)
        elif value is not None:
            context[f"github.event.workflow_run.{field}"] = str(value)
    return context


def suite_context(suite: dict[str, Any]) -> dict[str, str]:
    """What ``github.*`` holds when ``suite`` completes and starts a check_suite workflow."""
    return {
        "github.event_name": "check_suite",
        "github.event.action": "completed",
        "github.event.check_suite.app.slug": str(suite["app"]),
        "github.event.check_suite.conclusion": str(suite["conclusion"]),
        "github.event.check_suite.head_branch": str(suite["head_branch"]),
    }


def label_context(label: dict[str, Any]) -> dict[str, str]:
    """What ``github.*`` holds when a label change starts hold-label.yml."""
    return {
        "github.event_name": "pull_request",
        "github.event.action": str(label["action"]),
        "github.event.label.name": str(label["label"]),
    }


def spaced(expression: object) -> str:
    """An expression with its whitespace collapsed, as YAML's folded scalars leave it."""
    return " ".join(str(expression).split())
